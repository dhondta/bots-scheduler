"""Settings shared by the tests. These run with another (empty) database than SQLite by setting TEST_DATABASE_URL."""
import configparser
import os
import shutil
import sys
import tempfile
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP = tempfile.mkdtemp(prefix="bots-scheduler-")
DATABASE = os.path.join(TEMP, "test.db")

config = configparser.ConfigParser()
config.read_dict({'sqlite': {'file_path': DATABASE}})
os.mkdir(os.path.join(TEMP, "data"))

from core.settings import configure
configure(Namespace(debug=False, port=18888, jobs=["jobs", "tests.samples"], data_dir=os.path.join(TEMP, "data"),
                    timezone="UTC", dbms="sqlite", db_config=config, db_profile="sqlite", jobs_table="t_jobs",
                    executions_table="t_executions", files_table="t_files", logs_table="t_logs", risks_table="t_risks",
                    settings_table="t_settings", tp_size=2, job_max=3,
                    job_coal=True, job_misfire=3600, tworkers=3, static_path=os.path.join(ROOT, "src", "static")))

from core import base, settings
from sqlalchemy.engine import make_url
if os.environ.get("TEST_DATABASE_URL"):
    settings.DATABASE_URL = make_url(os.environ["TEST_DATABASE_URL"])
sys.modules['botscheduler'] = base


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(TEMP, ignore_errors=True)
