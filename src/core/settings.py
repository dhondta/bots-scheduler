"""Settings of the server, set from the command-line options with configure()."""
import os
from sqlalchemy.engine import URL


# base settings
DEBUG              = False
HTTP_ADDRESS       = "127.0.0.1"
HTTP_PORT          = 8889
MAX_WORKERS        = 8       # threads for the blocking operations of the requests
JOB_CLASS_PACKAGES = ["jobs"]
DATA_BASE_DIR      = os.path.abspath("data")
STATIC_DIR_PATH    = os.path.abspath("src/static")

# database settings
DATABASE_URL          = "sqlite:///datastore.db"
JOBS_TABLENAME        = "scheduler_jobs"
EXECUTIONS_TABLENAME  = "scheduler_execution"
FILES_TABLENAME       = "scheduler_files"
AUDIT_LOGS_TABLENAME  = "scheduler_jobauditlog"
RISKS_TABLENAME       = "scheduler_risks"
SETTINGS_TABLENAME    = "scheduler_settings"

# scheduler settings
TIMEZONE              = "UTC"
THREAD_POOL_SIZE      = 2
JOB_MAX_INSTANCES     = 3
JOB_COALESCE          = True
JOB_MISFIRE_GRACE_SEC = 3600


def database_url(config, profile, dbms):
    """Get the URL of a database profile.

    :param config:  ConfigParser instance
    :param profile: section of the configuration
    :param dbms:    database management system (sqlite|mysql|postgresql)
    """
    d = dict(config.items(profile, raw=True))  # raw=True: no interpolation, as passwords can contain "%"
    if dbms == "sqlite":
        return URL.create("sqlite", database=d['file_path'])
    query = {'sslmode': d.get('sslmode', "disable")} if dbms == "postgresql" else {}
    return URL.create({'mysql': "mysql+pymysql", 'postgresql': "postgresql+psycopg2"}[dbms], d['user'], d['password'],
                      d['hostname'], int(d['port']), d['database'], query)


def configure(namespace):
    """Set the settings from the options.

    :param namespace: options' namespace
    """
    ns = namespace
    globals().update(
        DEBUG=ns.debug,
        HTTP_PORT=ns.port + 1,
        MAX_WORKERS=ns.tworkers,
        JOB_CLASS_PACKAGES=ns.jobs,
        DATA_BASE_DIR=os.path.abspath(ns.data_dir),
        STATIC_DIR_PATH=os.path.abspath(ns.static_path),
        DATABASE_URL=database_url(ns.db_config, ns.db_profile, ns.dbms),
        JOBS_TABLENAME=ns.jobs_table,
        EXECUTIONS_TABLENAME=ns.executions_table,
        FILES_TABLENAME=ns.files_table,
        AUDIT_LOGS_TABLENAME=ns.logs_table,
        RISKS_TABLENAME=ns.risks_table,
        SETTINGS_TABLENAME=ns.settings_table,
        TIMEZONE=ns.timezone,
        THREAD_POOL_SIZE=ns.tp_size,
        JOB_MAX_INSTANCES=ns.job_max,
        JOB_COALESCE=ns.job_coal,
        JOB_MISFIRE_GRACE_SEC=ns.job_misfire,
    )
