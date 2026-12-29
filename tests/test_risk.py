"""Tests for the findings, their criticity and the risk scores."""
import json
import pytest
from core import base
from core.datastore import now
from core.scheduler import get_available_jobs
from datetime import timedelta
from importlib import import_module
from tests.test_server import CRON, ServerTestCase
from unittest.mock import patch

SAMPLE, RISK = "tests.samples.sample.FindingsJob", "jobs.risk.RiskReportJob"


@pytest.mark.parametrize("criticities,score,level", [
    ([], 0, "info"), (["info"] * 1000, 0, "info"), (["low"], 1, "low"), (["low"] * 1000, 24, "low"),
    (["medium"], 25, "medium"), (["high"], 50, "high"), (["high"] + ["low"] * 99, 50, "high"),
    (["critical"], 75, "critical"), (["critical"] * 2, 88, "critical"), (["critical"] * 1000, 100, "critical"),
])
def test_risk_score(criticities, score, level):
    assert base.risk_score(criticities) == score and base.criticity(score) == level


@pytest.mark.parametrize("score,level,color,position", [
    (0, "info", "gray", 0), (1, "low", "green", 13), (24, "low", "green", 82), (25, "medium", "orange", 85),
    (50, "high", "red", 157), (75, "critical", "darkred", 229), (100, "critical", "darkred", 298),
])
def test_gauge(score, level, color, position):
    assert base.COLORS[level] == color
    html = base.risk_gauge(score).html()
    assert "<b>%d/100</b> (%s)" % (score, level) in html and "<br>" not in html
    assert [html.count("bgcolor='%s'" % c) for c in ["gray", "green", "orange", "red", "darkred"]] == [1] * 5
    # the arrow points at the right color
    assert ("<td width='%d'" % (position - 6) in html) == (score > 0)
    limits = {'info': (0, 12), 'low': (12, 84), 'medium': (84, 156), 'high': (156, 228), 'critical': (228, 300)}
    assert score == 0 or limits[level][0] < position < limits[level][1]
    bar = base.risk_bar(score)
    assert "bgcolor='%s'" % color in bar and ("lightgray" in bar) == (score < 100)


def test_criticity_of_job_classes():
    assert all(j['criticity'] in base.CRITICITIES for j in get_available_jobs())
    assert base.JobBase.meta_info()['criticity'] == "medium"


@pytest.mark.parametrize("data,expected", [
    ({}, []), ([], []), ({'a': []}, []), (["a", "b"], [("a", ""), ("b", "")]),
    ({'a': ["x", "y"]}, [("a - x", ""), ("a - y", "")]),
    ({'1.2.3.4': {'Ports': "80", 'Names': "", 'Tags': ["a", "b"]}}, [("1.2.3.4", "Ports: 80, Tags: a, b")]),
    ([{'Empty': None, 'Name': "a", 'Date': "now"}], [("a", "Date: now")]),
    ({'h': {'Leaks': [{'URL': "u", 'N': 1}], 'Hosts': []}}, [("h - Leaks - u", "N: 1")]),
])
def test_findings_from_data(data, expected):
    assert list(base._itemize(data)) == expected


def run(function, **info):
    cls = type("Job", (base.JobBase, ), {'info': info, 'run': base.report(function)})
    job = cls("job", "execution")
    return job, job.run()


def test_default_findings():
    job, html = run(lambda self: base.findings("Title", {'a': "x", 'b': "y"}, {'c': "error"}), criticity="low")
    assert [f['title'] for f in job.findings] == ["a", "b"] and job.risk_score == 13 and job.unchecked == 1
    assert "Risk score: <b>13/100</b> (low)" in html
    # data of the job, for a report made otherwise
    def _run(self):
        self._data = ["a"]
        return base.Section("Title")
    assert run(_run)[0].risk_score == 25
    # the job tells that there is no problem
    def _run(self):
        self._data, self._notify = ["a"], False
        return base.findings("Title", self._data)
    job, html = run(_run)
    assert job.findings == [] and "Risk score: <b>0/100</b> (info)" in html
    # nothing to be scored
    job, html = run(lambda self: base.Section("Title"))
    assert job.findings is None and job.risk_score is None and "Risk score" not in html


def test_add_finding():
    def _run(self):
        self.add_finding("a", "low", "x" * 1000)
        self.add_finding("a", "critical")
        self.add_finding("a", "medium")
        self.add_finding("b")
        return base.findings("Title", ["ignored"])
    job, _ = run(_run, criticity="high")
    assert [(f['title'], f['criticity']) for f in job.findings] == [("a", "critical"), ("b", "high")]
    with pytest.raises(ValueError):
        run(lambda self: self.add_finding("a", "huge"))


def test_vulnerability_criticity():
    criticity = import_module("jobs.vulnerabilities").vulnerability_criticity
    for vulnerability, expected in [
        ({'exploited': True, 'severity': "LOW"}, "critical"), ({'epss': .1, 'cvss': 5}, "high"),
        ({'severity': "CRITICAL", 'epss': .001}, "high"), ({'cvss': 9.8}, "high"), ({'severity': "HIGH"}, "medium"),
        ({'cvss': 7.5}, "medium"), ({}, "medium"), ({'severity': "MEDIUM", 'cvss': 5.0}, "low"), ({'cvss': 2}, "low"),
    ]:
        assert criticity(vulnerability) == expected, vulnerability


def test_passwords_are_not_named(tmp_path):
    hibp = import_module("jobs.haveibeenpwned")
    (tmp_path / "p.txt").write_text("# passwords\nstrong\nsecret\n")
    with patch.object(hibp, "PwnedPasswordsBot") as bot:
        bot.return_value.__enter__.return_value.check_from_list.return_value = ["secret"]
        job = hibp.PwnedPasswordsJob("job", "execution")
        job.run(str(tmp_path / "p.txt"))
    assert [f['title'] for f in job.findings] == ["Password 2 of p.txt"] and "secret" not in json.dumps(job.findings)


class TestRiskReport(ServerTestCase):
    def tearDown(self):
        self.server.scheduler.datastore._execute(self.server.scheduler.datastore.risks.delete())
        super().tearDown()

    def report(self, days=7):
        with patch.object(base, "MAIL_PROFILES", ["test"]), patch.object(base, "email") as email:
            execution = self.execute(RISK, days)
        assert execution['state'] == "succeeded", execution['result']
        assert execution['risk_score'] is None  # its findings are those of the other jobs
        return email.call_args.args[1][0]._data, json.loads(execution['result'])

    def test_execution(self):
        e = self.execute(SAMPLE, "a b", "")
        assert (e['risk_score'], e['criticity']) == (62, "high")
        assert e['findings'][0] == {'title': "a", 'criticity': "high", 'details': "<details>"}

    def test_report(self):
        subject, html = self.report()
        assert subject == "Risk score: 0/100 (info)" and "No job looked for findings" in html
        first = self.api("jobs", "POST", dict(CRON, name="<First>", job_class_string=SAMPLE,
                                              pub_args=["a b", "low"]), 201)['job_id']
        self.api("executions/" + first, "POST")
        self.api("executions/" + first, "POST")  # same findings
        self.execute(SAMPLE, "c", "critical")
        self.execute("tests.samples.sample.FailingJob", "ips.txt", "x")
        deleted = self.add_job(SAMPLE, "deleted", "critical")
        self.api("executions/" + deleted, "POST")
        self.api("jobs/" + deleted, "DELETE")
        subject, html = self.report()
        assert subject == "Risk score: 75/100 (critical)" and "Findings: 1 critical, 2 low." in html
        assert "&lt;First&gt;" in html and "&lt;details&gt;" in html and "deleted" not in html
        assert html.index(">Critical<") < html.index(">Low<") and html.count(">Low<") == 2
        assert "last execution failed" in html and "entries not checked: 1" in html
        assert "previous period" not in html

    def test_period(self):
        store, jid = self.server.scheduler.datastore, self.add_job(SAMPLE, "a", "")
        for eid, days, level in [("p1", 0, "low"), ("p2", 3, "high"), ("p3", 10, "critical")]:
            store.add_risk(eid, jid, 0, [{'title': "a", 'criticity': level, 'details': ""}])
            store._execute(store.risks.update().where(store.risks.c.eid == eid)
                                .values(created_time=now() - timedelta(days=days)))
        subject, html = self.report()
        # the last state of a finding prevails
        assert subject == "Risk score: 1/100 (low)" and "previous period: <b>75/100</b> (critical)" in html
        assert self.report(1)[0] == "Risk score: 1/100 (low)"

    def test_name_of_the_organization(self):
        with patch.object(base.organization, "name", "A&B"):
            subject, html = self.report()
        assert subject == "A&amp;B - Risk score: 0/100 (info)" and "<h2>A&amp;B - Risk score" in html

    def test_maximum(self):
        risk = import_module("jobs.risk")
        self.execute(SAMPLE, "a b c", "")
        with patch.object(risk, "MAX_FINDINGS", 2):
            html = self.report()[1]
        assert html.count(">High<") == 2 and "Other findings, not listed: 1" in html
