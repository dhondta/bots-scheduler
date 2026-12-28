"""Mapping of the command-line options to the settings of NdScheduler."""
import os
from ndscheduler import settings
from urllib.parse import quote_plus


__all__ = ["configure", "database_config"]


def database_config(config, profile, dbms):
    """Get the configuration dictionary of a database profile, in the format expected by the providers of NdScheduler.

    :param config:  ConfigParser instance
    :param profile: section of the configuration
    :param dbms:    database management system (sqlite|mysql|postgresql)
    """
    # raw=True: no interpolation, as passwords can contain "%"
    d = dict(config.items(profile, raw=True))
    if dbms != "sqlite":
        # NdScheduler formats these values into a URL, with the port as an integer
        d['port'] = int(d['port'])
        for k in ["user", "password"]:
            d[k] = quote_plus(d[k])
        if dbms == "postgresql":
            d.setdefault('sslmode', "disable")
    return d


def configure(namespace):
    """Set the settings of NdScheduler. This must be called before importing the other modules of this package, as
    NdScheduler reads some settings (i.e. names of tables and number of workers) while its modules are imported.

    :param namespace: options' namespace
    """
    ns = namespace
    # 1. base settings
    settings.DEBUG = ns.debug
    settings.HTTP_ADDRESS = "127.0.0.1"
    settings.HTTP_PORT = ns.port + 1
    settings.JOB_CLASS_PACKAGES = ns.jobs
    settings.DATA_BASE_DIR = os.path.abspath(ns.data_dir)
    settings.TIMEZONE = ns.timezone
    # NB: SCHEDULER_CLASS is not handled
    # 2. database settings
    settings.DATABASE_CLASS = "ndscheduler.core.datastore.providers.%s.Datastore%s" % (ns.dbms, ns.dbms.capitalize())
    settings.DATABASE_CONFIG_DICT = database_config(ns.db_config, ns.db_profile, ns.dbms)
    settings.JOBS_TABLENAME       = ns.jobs_table
    settings.EXECUTIONS_TABLENAME = ns.executions_table
    settings.FILES_TABLENAME      = ns.files_table
    settings.AUDIT_LOGS_TABLENAME = ns.logs_table
    # 3. other settings
    settings.THREAD_POOL_SIZE      = ns.tp_size
    settings.JOB_MAX_INSTANCES     = ns.job_max
    settings.JOB_COALESCE          = ns.job_coal
    settings.JOB_MISFIRE_GRACE_SEC = ns.job_misfire
    settings.TORNADO_MAX_WORKERS   = ns.tworkers
    # 4. layout settings
    # settings.APP_INDEX_PAGE left as default (index.html)
    settings.STATIC_DIR_PATH = settings.TEMPLATE_DIR_PATH = os.path.abspath(ns.static_path)
