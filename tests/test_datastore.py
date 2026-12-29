"""Tests for the datastore ; these run with other databases than SQLite by setting TEST_DATABASE_URL."""
import os
import pickle
import pytest
from apscheduler.triggers.cron import CronTrigger
from core import settings
from core.datastore import RUN_JOB, Datastore, now
from core.scheduler import run_job
from datetime import timedelta, timezone
from sqlalchemy import MetaData, create_engine, inspect, select
from sqlalchemy.engine import make_url
from unittest.mock import MagicMock


@pytest.fixture
def datastore(tmp_path, monkeypatch):
    url = make_url(os.environ.get("TEST_DATABASE_URL") or "sqlite:///%s" % (tmp_path / "x.db"))
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    metadata, engine = MetaData(), create_engine(url)
    names = [settings.JOBS_TABLENAME, settings.JOBS_TABLENAME + "_backup", settings.EXECUTIONS_TABLENAME,
             settings.AUDIT_LOGS_TABLENAME, settings.FILES_TABLENAME]
    # only drop the tables of the tests
    metadata.reflect(engine, only=[n for n in inspect(engine).get_table_names() if n in names])
    metadata.drop_all(engine)
    engine.dispose()
    d = Datastore()
    d.jobs_t.create(d.engine, checkfirst=True)
    yield d
    d.shutdown()


def state(job_id, func):
    return {'version': 1, 'id': job_id, 'func': func, 'trigger': CronTrigger(minute="*/5", timezone="UTC"),
            'executor': "default", 'args': ("tests.samples.sample.TokensJob", job_id, "a"), 'kwargs': {}, 'name': "test",
            'misfire_grace_time': 3600, 'coalesce': True, 'max_instances': 3, 'next_run_time': None}


def rows(datastore, table):
    return {r.id: (r.next_run_time, r.job_state) for r in datastore._select(select(table))}


def test_migration(datastore):
    states = {
        "old": pickle.dumps(state("old", "ndscheduler.core.scheduler.base:SingletonScheduler.run_job")),
        "new": pickle.dumps(state("new", RUN_JOB)),
        "bad": b"not a pickle",
    }
    for job_id, data in states.items():
        datastore._execute(datastore.jobs_t.insert().values(id=job_id, job_state=data))
    before = rows(datastore, datastore.jobs_t)
    datastore.start(MagicMock(), "default")
    after = rows(datastore, datastore.jobs_t)
    assert after["new"] == before["new"] and after["bad"] == before["bad"]
    assert pickle.loads(after["old"][1])['func'] == RUN_JOB
    backup = datastore.jobs_t.to_metadata(MetaData(), name=datastore.jobs_t.name + "_backup")
    saved = {k: v for k, v in before.items() if k != "new"}
    assert rows(datastore, backup) == saved
    # APScheduler removes the unreadable job, not the migrated one
    assert {j.id: j.func for j in datastore.get_all_jobs()} == {"old": run_job, "new": run_job}
    # doing it again changes nothing
    jobs = rows(datastore, datastore.jobs_t)
    datastore.start(MagicMock(), "default")
    assert rows(datastore, datastore.jobs_t) == jobs and rows(datastore, backup) == saved


def test_no_backup_without_migration(datastore):
    datastore.start(MagicMock(), "default")
    assert datastore.jobs_t.name + "_backup" not in inspect(datastore.engine).get_table_names()


def test_records(datastore):
    datastore.start(MagicMock(), "default")
    start = now()
    datastore.add_execution("e1", "unknown", "scheduled")
    datastore.update_execution("e1", "succeeded", result="é\U0001f600" * 20000)
    datastore.add_risk("e1", "unknown", 88, [{'title': "é", 'criticity': "critical", 'details': ""}] * 2, 3)
    datastore.add_execution("e2", "unknown", "running")
    datastore.add_execution("e3", "j3", "failed")
    datastore.add_audit_log("j1", "Job", "added", "alice")
    with open(os.path.join(settings.DATA_BASE_DIR, "a.txt"), 'w') as f:
        f.write("# Description\n1\n2\n")
    try:
        datastore.reset_datafiles()
        assert datastore.get_datafile("a.txt")['entries'] == 2
    finally:
        os.remove(f.name)
    end = now()
    execution = next(e for e in datastore.get_executions(start, end) if e['execution_id'] == "e1")
    assert (execution['risk_score'], execution['criticity'], len(execution['findings'])) == (88, "critical", 2)
    assert datastore.get_execution("e2")['risk_score'] is None
    risk, = datastore.get_risks(start, end)
    assert risk['findings'][0]['title'] == "é" and risk['unchecked'] == 3
    assert datastore.get_last_states(start, end) == {'unknown': "succeeded", 'j3': "failed"}
    assert execution['state'] == "succeeded" and execution['result'] == "é\U0001f600" * 20000
    assert execution == datastore.get_execution("e1") and "job" not in execution
    assert execution['scheduled_time'].endswith("+00:00")
    # the timezone of the range is taken into account
    paris = timezone(timedelta(hours=1))
    log, = datastore.get_audit_logs(start.astimezone(paris), end.astimezone(paris))
    assert (log['event'], log['user'], log['description']) == ("added", "alice", "")
    assert datastore.get_audit_logs(start - timedelta(hours=1), end - timedelta(hours=1)) == []
    datastore.reset_datafiles()
    assert datastore.get_datafile("a.txt") is None
