"""Settings shared by the tests. NdScheduler reads its settings while it is imported, hence these are set here, once."""
import configparser
import os
import shutil
import sys
import tempfile
from argparse import Namespace

os.environ['NDSCHEDULER_SETTINGS_MODULE'] = "ndscheduler.default_settings"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP = tempfile.mkdtemp(prefix="bots-scheduler-")
DATABASE = os.path.join(TEMP, "test.db")

config = configparser.ConfigParser()
config.read_dict({'sqlite': {'file_path': DATABASE}})
os.mkdir(os.path.join(TEMP, "data"))

from core.config import configure
configure(Namespace(debug=False, port=18888, jobs=["jobs", "tests.samples"], data_dir=os.path.join(TEMP, "data"),
                    timezone="UTC", dbms="sqlite", db_config=config, db_profile="sqlite", jobs_table="t_jobs",
                    executions_table="t_executions", files_table="t_files", logs_table="t_logs", tp_size=2, job_max=3,
                    job_coal=True, job_misfire=3600, tworkers=3, static_path=os.path.join(ROOT, "static")))

from core import base
sys.modules['botscheduler'] = base


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(TEMP, ignore_errors=True)
