"""Tests for the REST API, with a real HTTP server and a SQLite database."""
import json
import os
import pytest
import time
from core.server import BotsSchedulerServer
from ndscheduler import settings
from ndscheduler.core.scheduler_manager import SchedulerManager
from tornado.testing import AsyncHTTPTestCase
from urllib.parse import quote

API  = "/api/v1/"
CRON = {'month': "*", 'day_of_week': "*", 'day': "*", 'hour': "*", 'minute': "0"}


class ServerTestCase(AsyncHTTPTestCase):
    def get_app(self):
        SchedulerManager.instance = None
        with open(os.path.join(settings.DATA_BASE_DIR, "ips.txt"), 'w') as f:
            f.write("# IP addresses\n1.2.3.4\n5.6.7.8\n")
        self.server = BotsSchedulerServer(SchedulerManager.get_instance())
        self.server.start_scheduler()
        return self.server.application

    @property
    def sched(self):
        """ APScheduler's instance. """
        return self.server.scheduler_manager.sched

    def tearDown(self):
        for job in self.sched.get_jobs():
            job.remove()
        self.server.stop_scheduler()
        super().tearDown()

    def api(self, path, method="GET", body=None, code=200, headers=None):
        headers = dict(headers or {}, **{'X-Forwarded-User': "alice"})
        if isinstance(body, dict):
            headers['Content-Type'], body = "application/json; charset=utf-8", json.dumps(body)
        r = self.fetch(API + path, method=method, body=body, headers=headers, allow_nonstandard_methods=True)
        assert r.code == code, (r.code, r.reason, r.body)
        return json.loads(r.body) if r.code < 300 and r.body else r

    def upload(self, filename, content, code=201, ctype="text/plain"):
        body = b"--X\r\nContent-Disposition: form-data; name=\"file\"; filename=\"" + filename.encode() + \
               b"\"\r\nContent-Type: " + ctype.encode() + b"\r\n\r\n" + content + b"\r\n--X--\r\n"
        return self.api("files", "POST", body, code, {'Content-Type': "multipart/form-data; boundary=X"})

    def add_job(self, cls, *args):
        return self.api("jobs", "POST", dict(CRON, name="test", job_class_string=cls, pub_args=args), 201)['job_id']

    def wait_for(self, function, timeout=5):
        end = time.time() + timeout
        while time.time() < end:
            if function():
                return
            time.sleep(.05)
        raise AssertionError("timeout")

    def execute(self, cls, *args):
        eid = self.api("executions/" + self.add_job(cls, *args), "POST")['execution_id']
        return self.api("executions/" + eid)


class TestServer(ServerTestCase):
    def test_index(self):
        r = self.fetch("/")
        assert r.code == 200 and b"tests.samples.sample.EntriesJob" in r.body and b"jobs.shodan" in r.body
        assert b"jobs.shell" not in r.body and b"sample.Parent" not in r.body

    def test_static_files(self):
        assert b"files-view" in self.fetch("/static/js/app.js").body  # redefined in this project
        assert self.fetch("/static/js/vendor/require.js").code == 200  # from NdScheduler
        assert self.fetch("/static/unknown.js").code == 404
        for path in ["/static/../core/base.py", "/static/%2e%2e/core/base.py", "/static/%2e%2e/%2e%2e/job.py"]:
            assert self.fetch(path).code in [403, 404]

    def test_jobs(self):
        jid = self.add_job("tests.samples.sample.TokensJob", "a")
        assert [j['job_id'] for j in self.api("jobs")['jobs']] == [jid]
        self.api("jobs/" + jid, "PUT", dict(CRON, name="new", job_class_string="tests.samples.sample.TokensJob",
                                            pub_args=["b", "c"], minute="*/5"))
        self.wait_for(lambda: self.api("jobs/" + jid)['name'] == "new")
        job = self.api("jobs/" + jid)
        assert job['pub_args'] == ["b", "c"] and job['minute'] == "*/5"
        self.api("jobs/" + jid, "PATCH")
        assert self.api("jobs/" + jid)['next_run_time'] == ""
        self.api("jobs/" + jid, "OPTIONS")
        assert self.api("jobs/" + jid)['next_run_time'] != ""
        self.api("jobs/" + jid, "DELETE")
        self.wait_for(lambda: self.api("jobs")['jobs'] == [])
        self.wait_for(lambda: {"modified", "paused", "resumed", "deleted"} & \
                              {l['event'] for l in self.api("logs")['logs'] if l['job_id'] == jid} | {"added"})
        assert {l['user'] for l in self.api("logs")['logs'] if l['job_id'] == jid} == {"alice"}

    def test_errors_do_not_hang(self):
        self.api("jobs/unknown", code=400)
        self.api("executions/unknown", code=400)
        self.api("executions/unknown", "POST", code=400)
        self.api("logs?time_range_start=bad", code=500)
        self.api("jobs", "POST", {'name': "x"}, 400)

    def test_execution(self):
        e = self.execute("tests.samples.sample.EntriesJob", "ips.txt", "<é>")
        assert e['state'] == "succeeded", e
        report = json.loads(e['result'])
        assert "1.2.3.4" in report and "&lt;é&gt;" in report and "IP addresses" not in report
        assert e['execution_id'] in [x['execution_id'] for x in self.api("executions")['executions']]

    def test_execution_with_all_tokens(self):
        e = self.execute("tests.samples.sample.TokensJob", "a", "b", "c")
        assert "a|b|c" in e['result'], e

    def test_failed_execution(self):
        e = self.execute("tests.samples.sample.FailingJob", "ips.txt", "")
        assert e['state'] == "failed" and "&lt;b&gt;failed" in e['result']

    def test_file_argument_outside_data_dir(self):
        for path in ["../test.db", "/etc/passwd"]:
            # in this case, NdScheduler records the execution but does not return its identifier
            jid = self.add_job("tests.samples.sample.EntriesJob", path, "")
            self.api("executions/" + jid, "POST")
            e = [x for x in self.api("executions")['executions'] if x['job']['job_id'] == jid][0]
            assert e['state'] == "scheduled error" and "Bad data file path" in e['result']

    def test_files(self):
        content = b"# My description\nabc\n\ndef\n"
        for name, ctype in [("a.txt", "text/plain"), ("sub/50% #1.lst", "application/octet-stream")]:
            assert self.upload(name, content, ctype=ctype) == {'file': name}
            with open(os.path.join(settings.DATA_BASE_DIR, name), 'rb') as f:
                assert f.read() == content
            f = [f for f in self.api("files")['files'] if f['filename'] == name][0]
            assert (f['description'], f['entries'], f['user']) == ("My description", 2, "alice")
            self.upload(name, content, 400)
            url = "files/" + quote(name, safe="")
            self.api(url, "OPTIONS")
            assert self.api(url, "DELETE") == {'file': name}
            self.api(url, "DELETE", code=404)
            self.api(url, "OPTIONS", code=404)
            assert name not in [f['filename'] for f in self.api("files")['files']]
        assert {"file added", "file deleted"} <= {l['event'] for l in self.api("logs")['logs']}

    def test_bad_files(self):
        self.upload("a.exe", b"abc", 400)
        self.upload("a.txt", b"abc", 400, "text/html")
        assert self.upload("a.txt", b"abc\n\xc3\xa9", 400).reason == "Bad character at line 2"
        self.api("files", "POST", b"", 400)
        assert not os.path.exists(os.path.join(settings.DATA_BASE_DIR, "a.txt"))

    def test_directory_traversal(self):
        root = os.path.dirname(settings.DATA_BASE_DIR)
        victim = os.path.join(root, "victim.txt")
        with open(victim, 'w') as f:
            f.write("x")
        os.makedirs(settings.DATA_BASE_DIR + "-other", exist_ok=True)
        for path in ["../victim.txt", "x/../../victim.txt", victim]:
            self.api("files/" + quote(path, safe=""), "OPTIONS", code=400)
            self.api("files/" + quote(path, safe=""), "DELETE", code=400)
        assert os.path.exists(victim)
        for path in ["../new.txt", "../data-other/new.txt", "../newdir/new.txt"]:
            self.upload(path, b"x", 400)
        assert not os.path.exists(os.path.join(root, "new.txt")) and not os.path.exists(os.path.join(root, "newdir"))


@pytest.mark.parametrize("content", [b"\xff\xfe\n", b""])
def test_metadata_of_any_file(tmp_path, content):
    from core.files import get_file_metadata
    (tmp_path / "f").write_bytes(content)
    assert get_file_metadata(str(tmp_path / "f")) == ("", int(content != b""))
