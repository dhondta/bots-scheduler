"""Storage of the jobs, their executions, the audit logs and the metadata of the data files in a SQL database."""
import json
import logging
import os
import pickle
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text, Unicode, select
from sqlalchemy.dialects import mysql

from . import settings
from .base import criticity


# these values are stored in the database
EXECUTION_STATES = {
    0: "scheduled",
    1: "running",
    2: "stopping",
    3: "stopped",
    4: "failed",
    5: "succeeded",
    6: "timeout",
    7: "scheduled error",
}
AUDIT_EVENTS = {
    0: "added",
    1: "modified",
    2: "deleted",
    3: "paused",
    4: "resumed",
    5: "custom_run",
    6: "file added",
    7: "file deleted",
    8: "settings modified",
}
STATE_IDS = {v: k for k, v in EXECUTION_STATES.items()}
EVENT_IDS = {v: k for k, v in AUDIT_EVENTS.items()}

# MySQL rounds to the nearest second by default, hence a new record could be in the future
DATETIME = DateTime(timezone=True).with_variant(mysql.DATETIME(fsp=6), "mysql")

# function called by APScheduler for running a job ; the stored jobs refer to it, hence do NOT move or rename it without
#  a migration: APScheduler removes the jobs that it cannot restore from the database
RUN_JOB = "core.scheduler:run_job"

logger = logging.getLogger(__name__)


def data_path(filename):
    """Get the absolute path of a data file, making sure that it is inside settings.DATA_BASE_DIR.

    :param str filename: path to the data file, relative to settings.DATA_BASE_DIR
    :raises ValueError:  if the path is outside settings.DATA_BASE_DIR
    """
    root = os.path.abspath(settings.DATA_BASE_DIR)
    path = os.path.abspath(os.path.join(root, filename))
    if not path.startswith(os.path.join(root, "")):
        raise ValueError("Bad data file path")
    return path


def get_file_metadata(filename):
    """Get the description and lines count of a data file."""
    c, d = 0, ""
    with open(filename, encoding="utf-8", errors="replace") as f:
        for i, l in enumerate(f):
            if i == 0 and l.startswith("#"):
                d = l[1:].strip()
            if len(l.strip()) > 0 and not l.startswith("#"):
                c += 1
    return d, c


def job_to_dict(job):
    """Get the class, arguments and schedule of an APScheduler's job. Its arguments are the path of the job class, the
    job identifier and then the arguments of the job class."""
    fields = {f.name: str(f) for f in job.trigger.fields}
    d = {k: fields[k] for k in ["month", "day", "week", "day_of_week", "hour", "minute"]}
    d.update(job_id=job.id, name=job.name, job_class_string=job.args[0], pub_args=list(job.args[2:]))
    return d


def now():
    """Get the current time, with the timezone."""
    return datetime.now(timezone.utc)


def _isoformat(time):
    """Format a time from the database ; SQLite and MySQL do not keep the timezone, which is always UTC."""
    return (time.replace(tzinfo=timezone.utc) if time.tzinfo is None else time.astimezone(timezone.utc)).isoformat()


class Datastore(SQLAlchemyJobStore):
    """Job store of APScheduler with additional tables."""
    def __init__(self):
        metadata = MetaData()
        # the jobs table is defined and created by the parent class
        super().__init__(url=settings.DATABASE_URL, tablename=settings.JOBS_TABLENAME, metadata=metadata)
        self.executions = Table(
            settings.EXECUTIONS_TABLENAME, metadata,
            Column('eid', Unicode(191), primary_key=True),
            Column('hostname', Text),
            Column('pid', Integer),
            Column('state', Integer, nullable=False),
            Column('scheduled_time', DATETIME, nullable=False, default=now),
            Column('updated_time', DATETIME, default=now, onupdate=now),
            Column('description', Text),
            Column('result', Text().with_variant(mysql.LONGTEXT, "mysql")),  # TEXT is limited to 64 KB in MySQL
            Column('job_id', Text, nullable=False),
            Column('task_id', Text))
        self.audit_logs = Table(
            settings.AUDIT_LOGS_TABLENAME, metadata,
            Column('job_id', Text, nullable=False),
            Column('job_name', Text, nullable=False),
            Column('event', Integer, nullable=False),
            Column('user', Text),
            Column('created_time', DATETIME, nullable=False, default=now),
            Column('description', Text))
        self.datafiles = Table(
            settings.FILES_TABLENAME, metadata,
            # MySQL cannot use a column of type TEXT as a primary key
            Column('filename', Text().with_variant(String(512), "mysql"), primary_key=True),
            Column('user', Text),
            Column('created_time', DATETIME, nullable=False, default=now),
            Column('entries', Integer),
            Column('description', Text))
        # one record per execution that looked for findings
        self.risks = Table(
            settings.RISKS_TABLENAME, metadata,
            Column('eid', Unicode(191), primary_key=True),
            Column('job_id', Text, nullable=False),
            Column('created_time', DATETIME, nullable=False, default=now),
            Column('score', Integer, nullable=False),
            Column('findings', Text().with_variant(mysql.LONGTEXT, "mysql"), nullable=False),  # JSON
            Column('unchecked', Integer, nullable=False))  # number of entries that could not be checked
        self.settings = Table(
            settings.SETTINGS_TABLENAME, metadata,
            Column('name', String(191), primary_key=True),
            Column('value', Text().with_variant(mysql.LONGTEXT, "mysql"), nullable=False))  # JSON
        metadata.create_all(self.engine)

    def start(self, scheduler, alias):
        """Start the job store ; this is called by APScheduler before it loads any job."""
        super().start(scheduler, alias)
        self._migrate_jobs()

    def _migrate_jobs(self):
        """Update the jobs stored when this project relied on NdScheduler, as they refer to one of its functions. The
        original ones are first copied to another table."""
        jobs, table = {}, self.jobs_t
        with self.engine.begin() as connection:
            for row in connection.execute(select(table)).all():
                try:
                    state = pickle.loads(row.job_state)
                    if not state['func'].startswith("ndscheduler."):
                        continue
                    state['func'] = RUN_JOB
                    jobs[row.id] = (row, pickle.dumps(state, self.pickle_protocol))
                except Exception as e:  # APScheduler will not be able to restore it, hence will remove it
                    logger.error("Could not read job '%s' (%s)", row.id, e)
                    jobs[row.id] = (row, None)
            if not jobs:
                return
            backup = table.to_metadata(MetaData(), name=table.name + "_backup")
            backup.indexes.clear()  # the names of indexes are unique in SQLite and PostgreSQL
            backup.create(connection, checkfirst=True)
            connection.execute(backup.delete().where(backup.c.id.in_(list(jobs))))
            connection.execute(backup.insert(), [dict(row._mapping) for row, _ in jobs.values()])
            for job_id, (_, state) in jobs.items():
                if state is not None:
                    connection.execute(table.update().where(table.c.id == job_id).values(job_state=state))
        logger.info("Migrated %d job(s) ; the original ones are in table '%s'",
                    len([s for _, s in jobs.values() if s is not None]), backup.name)

    def _execute(self, statement):
        with self.engine.begin() as connection:
            connection.execute(statement)

    def _select(self, statement):
        with self.engine.connect() as connection:
            return connection.execute(statement).all()

    def _select_range(self, table, column, start, end, order_by):
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)  # SQLite ignores the timezone
        return self._select(select(table).where(column.between(start, end)).order_by(order_by.desc()))

    # executions of jobs
    def add_execution(self, execution_id, job_id, state, **kwargs):
        """Insert an execution.

        :param str execution_id: execution identifier
        :param str job_id:       job identifier
        :param str state:        one of EXECUTION_STATES
        :param dict kwargs:      values of the other columns
        """
        self._execute(self.executions.insert().values(eid=execution_id, job_id=job_id, state=STATE_IDS[state], **kwargs))

    def update_execution(self, execution_id, state, **kwargs):
        """Update an execution (see add_execution)."""
        self._execute(self.executions.update().where(self.executions.c.eid == execution_id)
                          .values(state=STATE_IDS[state], **kwargs))

    def get_execution(self, execution_id):
        """Get an execution as a dictionary, or None."""
        for row in self._select(select(self.executions).where(self.executions.c.eid == execution_id)):
            risk = self._select(select(self.risks).where(self.risks.c.eid == execution_id))
            return self._build_execution(row, self.lookup_job(row.job_id), risk[0] if risk else None)

    def get_executions(self, start, end):
        """Get the executions scheduled between two datetimes, the last updated one first."""
        t, jobs = self.executions.c, {}
        rows = self._select_range(self.executions, t.scheduled_time, start, end, t.updated_time)
        for row in rows:
            if row.job_id not in jobs:
                jobs[row.job_id] = self.lookup_job(row.job_id)
        ids = select(t.eid).where(t.scheduled_time.between(start.astimezone(timezone.utc), end.astimezone(timezone.utc)))
        risks = {r.eid: r for r in self._select(select(self.risks).where(self.risks.c.eid.in_(ids)))}
        return [self._build_execution(row, jobs[row.job_id], risks.get(row.eid)) for row in rows]

    def get_last_states(self, start, end):
        """Get the state of the last finished execution of each job between two datetimes, by job identifier."""
        t, finished = self.executions.c, [STATE_IDS[s] for s in ["failed", "scheduled error", "succeeded"]]
        start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
        return {row.job_id: EXECUTION_STATES[row.state] for row in self._select(
            select(t.job_id, t.state).where(t.scheduled_time.between(start, end), t.state.in_(finished))
                                     .order_by(t.scheduled_time))}

    # findings and risk scores
    def add_risk(self, execution_id, job_id, score, findings, unchecked=0):
        """Insert the findings of an execution.

        :param str execution_id: execution identifier
        :param str job_id:       job identifier
        :param int score:        risk score
        :param list findings:    findings (see core.base.JobBase.add_finding)
        :param int unchecked:    number of entries that could not be checked
        """
        self._execute(self.risks.insert().values(eid=execution_id, job_id=job_id, score=score, unchecked=unchecked,
                                                 findings=json.dumps(findings)))

    def get_risks(self, start, end):
        """Get the findings of the executions between two datetimes, the last one first."""
        t = self.risks.c
        return [{
            'execution_id': row.eid,
            'job_id': row.job_id,
            'created_time': _isoformat(row.created_time),
            'risk_score': row.score,
            'findings': json.loads(row.findings),
            'unchecked': row.unchecked,
        } for row in self._select_range(self.risks, t.created_time, start, end, t.created_time)]

    def _build_execution(self, row, job, risk=None):
        d = {
            'execution_id': row.eid,
            'state': EXECUTION_STATES[row.state],
            'hostname': row.hostname,
            'pid': row.pid,
            'task_id': row.task_id,
            'description': row.description,
            'result': row.result,
            'scheduled_time': _isoformat(row.scheduled_time),
            'updated_time': _isoformat(row.updated_time),
            # None if the execution did not look for findings
            'risk_score': risk and risk.score,
            'criticity': risk and criticity(risk.score),
            'findings': risk and json.loads(risk.findings),
        }
        if job:
            d['job'] = job_to_dict(job)
            d['job']['task_name'] = d['job'].pop('job_class_string')
        return d

    # audit logs
    def add_audit_log(self, job_id, job_name, event, user="", description=""):
        """Insert an audit log.

        :param str job_id:      job identifier ("main" for the events related to data files and settings)
        :param str job_name:    job name
        :param str event:       one of AUDIT_EVENTS
        :param str user:        username
        :param str description: additional information about the event
        """
        self._execute(self.audit_logs.insert().values(job_id=job_id, job_name=job_name, event=EVENT_IDS[event],
                                                      user=user, description=description))

    def get_audit_logs(self, start, end):
        """Get the audit logs between two datetimes, the last one first."""
        t = self.audit_logs.c
        return [{
            'job_id': row.job_id,
            'job_name': row.job_name,
            'event': AUDIT_EVENTS[row.event],
            'user': row.user,
            'created_time': _isoformat(row.created_time),
            'description': row.description,
        } for row in self._select_range(self.audit_logs, t.created_time, start, end,
                                        t.created_time)]

    # settings
    def get_setting(self, name, default=None):
        """Get a setting made in the Web interface."""
        for row in self._select(select(self.settings.c.value).where(self.settings.c.name == name)):
            return json.loads(row.value)
        return default

    def set_setting(self, name, value):
        """Set a setting, given as a value that can be converted to JSON."""
        with self.engine.begin() as connection:
            connection.execute(self.settings.delete().where(self.settings.c.name == name))
            connection.execute(self.settings.insert().values(name=name, value=json.dumps(value)))

    # data files
    def add_datafile(self, filename, user=None):
        """Insert a data file.

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR
        :param str user:     username
        """
        description, entries = get_file_metadata(data_path(filename))
        self._execute(self.datafiles.insert().values(filename=filename, user=user, entries=entries,
                                                     description=description))

    def get_datafile(self, filename):
        """Get a data file as a dictionary, or None."""
        for row in self._select(select(self.datafiles).where(self.datafiles.c.filename == filename)):
            return self._build_datafile(row)

    def get_datafiles(self, start, end):
        """Get the data files created between two datetimes, the last one first."""
        t = self.datafiles.c
        return [self._build_datafile(row) for row in
                self._select_range(self.datafiles, t.created_time, start, end, t.created_time)]

    def _build_datafile(self, row):
        return {
            'filename': row.filename,
            'user': row.user,
            'created_time': _isoformat(row.created_time),
            'entries': row.entries,
            'description': row.description,
        }

    def remove_datafile(self, filename):
        """Remove a data file from the table (not from the disk)."""
        self._execute(self.datafiles.delete().where(self.datafiles.c.filename == filename))

    def reset_datafiles(self):
        """Update the table of data files according to the files in settings.DATA_BASE_DIR."""
        known = {row.filename for row in self._select(select(self.datafiles.c.filename))}
        found = {os.path.relpath(os.path.join(root, f), settings.DATA_BASE_DIR)
                 for root, _, files in os.walk(settings.DATA_BASE_DIR) for f in files}
        for filename in known - found:
            self.remove_datafile(filename)
        for filename in sorted(found - known):
            self.add_datafile(filename)
