"""Tests for the formats of the REST API and for the compatibility with existing databases. These only rely on the API, so
that they do not depend on the implementation."""
import json
import os
import pytest
import re
import sqlite3
from datetime import datetime, timedelta, timezone

from .conftest import DATABASE
from .test_server import CRON, ServerTestCase

LEGACY   = os.path.join(os.path.dirname(__file__), "samples", "ndscheduler.sql")
SAMPLE   = "tests.samples.sample."
UUID     = re.compile(r"^[0-9a-f]{32}$")
DATETIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00$")


class TestApi(ServerTestCase):
    def logs(self, job_id):
        return [l for l in self.api("logs")['logs'] if l['job_id'] == job_id]

    def test_job_format(self):
        r = self.api("jobs", "POST", {'name': "My job", 'job_class_string': SAMPLE + "TokensJob", 'pub_args': ["a", 1],
                                      'minute': "*/10", 'hour': "3"}, 201)
        assert list(r) == ["job_id"] and UUID.match(r['job_id'])
        job = self.api("jobs/" + r['job_id'])
        assert self.api("jobs") == {'jobs': [job]}
        next_run = datetime.fromisoformat(job.pop('next_run_time'))
        assert next_run.hour == 3 and next_run.utcoffset() == timedelta(0)
        # the fields that are less significant than those given get their minimum value, the others get "*"
        assert job == {'job_id': r['job_id'], 'name': "My job", 'job_class_string': SAMPLE + "TokensJob",
                       'pub_args': ["a", 1], 'month': "*", 'day': "*", 'week': "*", 'day_of_week': "*", 'hour': "3",
                       'minute': "*/10"}

    def test_job_without_arguments(self):
        jid = self.api("jobs", "POST", {'name': "x", 'job_class_string': SAMPLE + "TokensJob", 'day': "1"}, 201)['job_id']
        assert self.api("jobs/" + jid)['pub_args'] == []

    def test_execution_format(self):
        jid = self.add_job(SAMPLE + "TokensJob", "a")
        r = self.api("executions/" + jid, "POST")
        assert list(r) == ["execution_id"] and UUID.match(r['execution_id'])
        e = self.api("executions/" + r['execution_id'])
        assert e in self.api("executions")['executions']
        assert DATETIME.match(e.pop('scheduled_time')) and DATETIME.match(e.pop('updated_time'))
        assert re.match(r"^hostname: .+ \| pid: \d+$", e.pop('description'))
        assert "a" in json.loads(e.pop('result'))
        assert e.pop('hostname') and e.pop('pid') == os.getpid()
        assert e == {'execution_id': r['execution_id'], 'state': "succeeded", 'task_id': None,
                     'risk_score': None, 'criticity': None, 'findings': None,
                     'job': dict(CRON, job_id=jid, name="test", task_name=SAMPLE + "TokensJob", pub_args=["a"], week="*")}

    def test_scheduled_execution(self):
        jid = self.add_job(SAMPLE + "TokensJob", "scheduled")
        self.sched.modify_job(jid, next_run_time=datetime.now(timezone.utc))
        done = lambda: [e for e in self.api("executions")['executions'] if e['job']['job_id'] == jid and
                        e['state'] == "succeeded" and "scheduled" in e['result']]
        self.wait_for(done)
        assert len(done()) == 1 and self.api("jobs/" + jid)['next_run_time'] != ""

    def test_audit_logs(self):
        jid = self.add_job(SAMPLE + "TokensJob", "a")
        eid = self.api("executions/" + jid, "POST")['execution_id']
        self.api("jobs/" + jid, "PATCH")
        self.api("jobs/" + jid, "OPTIONS")
        self.api("jobs/" + jid, "PUT", dict(CRON, name="new", job_class_string=SAMPLE + "TokensJob", pub_args=["a"]))
        self.wait_for(lambda: len(self.logs(jid)) == 5)
        job = self.api("jobs/" + jid)
        logs = {l['event']: l for l in self.logs(jid)}
        assert set(logs) == {"added", "custom_run", "paused", "resumed", "modified"}
        for l in logs.values():
            assert set(l) == {"job_id", "job_name", "event", "user", "created_time", "description"}
            assert DATETIME.match(l['created_time']) and l['user'] == "alice"
        assert logs['added']['job_name'] == "test" and logs['modified']['job_name'] == "new"
        assert logs['added']['description'] == "" and logs['custom_run']['description'] == eid
        assert logs['modified']['description'] == \
               '<b>name</b>: <font color="red">test</font> => <font color="green">new</font><br>'
        # the description of a deleted job allows to create it again
        self.api("jobs/" + jid, "DELETE")
        self.wait_for(lambda: self.logs(jid) != [] and self.logs(jid)[0]['event'] == "deleted")
        assert json.loads(self.logs(jid)[0]['description']) == job

    def test_time_ranges(self):
        self.execute(SAMPLE + "TokensJob", "a")
        old = "?time_range_start=2001-01-01T00:00:00.000Z&time_range_end=2001-01-02T00:00:00.000Z"
        assert self.api("executions")['executions'] != [] and self.api("logs")['logs'] != []
        assert self.api("executions" + old) == {'executions': []} and self.api("logs" + old) == {'logs': []}
        assert self.api("files" + old) == {'files': []} and self.api("files")['files'] != []

    def test_disabled_jobs_are_hidden(self):
        jid = self.add_job("jobs.shell.ShellCommand", "touch", "/dev/null")
        self.api("executions/" + jid, "POST")
        assert self.api("jobs") == {'jobs': []} and self.logs(jid) == []
        assert [e for e in self.api("executions")['executions'] if e.get('job', {}).get('job_id') == jid] == []

    def test_unknown_job_class(self):
        jid = self.add_job("tests.samples.sample.UnknownJob")
        self.api("executions/" + jid, "POST")
        assert self.api("jobs") == {'jobs': []} and self.api("jobs/" + jid)['name'] == "test"


@pytest.mark.skipif("TEST_DATABASE_URL" in os.environ, reason="this uses a SQLite database")
class TestLegacyDatabase(ServerTestCase):
    """ Use a database created with NdScheduler 0.3.0, by version 1.3.0 of this project. """
    def get_app(self):
        with sqlite3.connect(DATABASE) as db, open(LEGACY) as f:
            for table, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
                db.execute("DROP TABLE " + table)
            db.executescript(f.read())
        db.close()
        return super().get_app()

    def test_content(self):
        jobs = {j['name']: j for j in self.api("jobs")['jobs']}
        assert set(jobs) == {"active", "paused"}
        active, paused = jobs['active'], jobs['paused']
        assert active['next_run_time'] != "" and paused['next_run_time'] == ""
        assert (active['pub_args'], active['minute'], active['hour'], active['day_of_week']) == \
               (["ips.txt", "é"], "*/5", "1-3", "mon-fri")
        # up to the creation of the database, as the active job can be triggered during the test according to the time
        period = "?time_range_start=2020-01-01T00:00:00Z&time_range_end=2026-12-28T19:00:00Z"
        e, = self.api("executions" + period)['executions']
        assert e['state'] == "succeeded" and e['job']['job_id'] == active['job_id'] and "1.2.3.4" in e['result']
        assert DATETIME.match(e['scheduled_time']) and DATETIME.match(e['updated_time'])
        assert [l['event'] for l in self.api("logs" + period)['logs'] if l['job_id'] != "main"] == \
               ["paused", "added", "custom_run", "added"]

    def test_jobs_still_work(self):
        jobs = {j['name']: j['job_id'] for j in self.api("jobs")['jobs']}
        assert self.api("executions/" + self.api("executions/" + jobs['active'], "POST")['execution_id'])['state'] == \
               "succeeded"
        self.api("jobs/" + jobs['paused'], "OPTIONS")
        assert self.api("jobs/" + jobs['paused'])['next_run_time'] != ""
        # triggered by the scheduler
        known = [e['execution_id'] for e in self.api("executions")['executions']]
        self.sched.modify_job(jobs['active'], next_run_time=datetime.now(timezone.utc))
        self.wait_for(lambda: [e for e in self.api("executions")['executions'] if e['execution_id'] not in known and
                               e['state'] == "succeeded"])
