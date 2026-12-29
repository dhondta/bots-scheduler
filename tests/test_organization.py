"""Tests for the profile of the organization and its use by the jobs."""
import configparser
import json
import pytest
from core import base
from core.organization import Organization
from core.vocabularies import COUNTRIES, SECTORS
from importlib import import_module
from unittest.mock import patch
from .test_jobs import ago, data, fake, run
from .test_server import ServerTestCase

PROFILE = {'name': " ACME  <&>", 'aliases': ["Acmesoft", "Road Runner Ltd", "", "Acmesoft"],
           'domains': ["Example.com", "example.org.", "example.com"], 'sectors': ["healthcare", "retail"],
           'countries': ["BE", "US"]}


@pytest.fixture
def profile():
    base.organization.load(PROFILE)
    yield base.organization
    base.organization.load()


def test_empty_profile():
    o = Organization()
    assert not any(o.to_dict().values()) and o.activities == []
    assert not o.owns("example.com") and not o.owns(None) and not o.is_named("ACME") and not o.is_named("")
    assert not o.in_sector("Healthcare") and not o.in_country("")


def test_vocabularies():
    known = {"Agriculture and Food Production", "Education", "Energy & Utilities", "Financial Services",
             "Government & Defense", "Healthcare", "Hospitality", "Manufacturing", "Professional Services",
             "Retail & E-Commerce", "Technology", "Transportation"}
    assert {n for s in SECTORS.values() for n in s.ransomwarelive} == known
    misp = [n for s in SECTORS.values() for n in s.misp]
    assert len(misp) == len(set(misp)) and len(SECTORS) == 34 and len(COUNTRIES) == 250
    assert len(set(COUNTRIES.values())) == 250 and all(len(c) == 2 and c.isupper() for c in COUNTRIES)


def test_profile():
    o = Organization()
    o.load(PROFILE)
    assert o.to_dict() == {'name': "ACME <&>", 'aliases': ["Acmesoft", "Road Runner Ltd"],
                           'domains': ["example.com", "example.org"], 'sectors': ["healthcare", "retail"],
                           'countries': ["BE", "US"]}
    assert o.owns("example.com") and o.owns("WWW.example.org.") and not o.owns("badexample.com")
    assert not o.owns("example.com.evil.net")
    assert o.is_named("the road runner LTD") and o.is_named("Acmesoft") and not o.is_named("Acmesoftware")
    assert o.activities == ["Healthcare", "Retail & E-Commerce"]
    # names of STIX, MISP and Ransomware.live
    assert all(map(o.in_sector, ["healthcare", "Health", "Healthcare", "eCommerce"])) and not o.in_sector("Technology")
    assert o.in_country("be") and not o.in_country("FR")


BAD_PROFILES = [
    {'domains': ["https://example.com"]}, {'domains': ["example"]}, {'domains': "example.com"}, {'sectors': ["magic"]},
    {'countries': ["Belgium"]}, {'countries': [1]}, {'sectors': [["healthcare"]]}, {'sector': ["healthcare"]},
    {'name': ["ACME"]}, {'name': "A" * 201}, {'aliases': ["a"] * 501}, ["name"], "ACME", 1,
]


@pytest.mark.parametrize("values", BAD_PROFILES)
def test_bad_profile(values):
    o = Organization()
    o.load({'name': "ACME"})
    with pytest.raises(ValueError):
        o.load(values)
    assert o.name == "ACME"


class TestSettings(ServerTestCase):
    def tearDown(self):
        self.sched.datastore.set_setting("organization", {})
        super().tearDown()
        base.organization.load()

    def logs(self):
        return [l for l in self.api("logs")['logs'] if l['event'] == "settings modified"]

    def test_organization(self):
        r, n = self.api("organization"), len(self.logs())
        assert not any(r['organization'].values())
        assert {'value': "BE", 'label': "Belgium"} in r['vocabularies']['countries']
        sector = [s for s in r['vocabularies']['sectors'] if s['value'] == "financial-services"][0]
        assert "Bank" in sector['misp'] and sector['ransomwarelive'] == ["Financial Services"]
        saved = self.api("organization", "PUT", PROFILE)['organization']
        assert saved['name'] == "ACME <&>" and saved == self.api("organization")['organization']
        assert base.organization.owns("www.example.com")  # used by the jobs without restarting
        self.api("organization", "PUT", PROFILE)  # not logged again, as nothing changes
        logs = self.logs()
        assert len(logs) == n + 1 and logs[0]['user'] == "alice" and "ACME &lt;&amp;&gt;" in logs[0]['description']
        # kept after a restart
        base.organization.load()
        from core.server import Server
        assert Server().scheduler.datastore.get_setting("organization") == saved == base.organization.to_dict()

    def test_bad_values(self):
        self.api("organization", "PUT", {'name': "ACME"})
        for values in BAD_PROFILES + [None]:
            if values is None:
                self.api("organization", "PUT", b"\xff{", 400)
            else:
                r = self.api("organization", "PUT", json.dumps(values), 400)
                assert json.loads(r.body)['error']
        assert self.api("organization")['organization']['name'] == "ACME"

    def test_bad_stored_profile(self):
        self.sched.datastore.set_setting("organization", {'sectors': ["removed"]})
        from core.server import Server
        Server()
        assert not any(base.organization.to_dict().values())


def victims():
    return [{'victim': name, 'domain': domain, 'group': "g", 'activity': activity, 'country': country,
             'discovered': ago(age)} for name, domain, activity, country, age in [
        ("Hospital", "h.be", "Healthcare", "BE", 1), ("Shop", "s.fr", "Retail & E-Commerce", "FR", 1),
        ("Bank", "b.be", "Financial Services", "BE", 1), ("Someone", "https://www.example.com/x", "Not Found", "", 1),
        ("Old", "o.be", "Healthcare", "BE", 6)]]


def execute(cls, *args):
    job = cls("job", "execution")
    return job, job.run(*args)


def test_ransomware_sector(profile):
    rl = import_module("jobs.ransomwarelive")
    with fake(rl.RansomwareLiveBot, recent=victims):
        job, html = execute(rl.RansomwareSectorJob, 3)
        assert {f['title']: f['criticity'] for f in job.findings} == {'Hospital': "medium", 'Shop': "low"}
        assert "Same sector and country" in html and "Healthcare, Retail &amp; E-Commerce" in html and "Old" not in html
        assert "only the last" not in html and "only the last 5 victims" in run(rl.RansomwareSectorJob, 7)[0]
        for sectors in [[], ["non-profit"]]:  # none, no equivalent
            profile.load({'sectors': sectors})
            with pytest.raises(ValueError):
                execute(rl.RansomwareSectorJob, 3)


def test_ransomware_relevance(profile, data):
    rl = import_module("jobs.ransomwarelive")
    with fake(rl.RansomwareLiveBot, country=lambda c: victims(), recent=victims):
        job, html = execute(rl.RansomwareCountryJob, "BE", 3)
        assert {f['title']: f['criticity'] for f in job.findings} == \
               {'Hospital': "medium", 'Shop': "low", 'Bank': "info", 'Someone': "critical"}
        assert "Your organization" in html and "Not Found" not in html
        # a supplier in the same sector stays as critical as the other ones
        job, _ = execute(rl.RansomwareRecentVictimsJob, data("hospital\nbank"))
        assert {f['title']: f['criticity'] for f in job.findings} == {'hospital - Hospital': "high", 'bank - Bank': "high"}
        profile.load()
        job, html = execute(rl.RansomwareCountryJob, "BE", 3)
        assert {f['criticity'] for f in job.findings} == {"info"} and "Relevance" not in html


def test_own_breach(profile):
    hibp = import_module("jobs.haveibeenpwned")
    breach = lambda name, domain: {'Title': name, 'Domain': domain, 'BreachDate': "2026-01-01", 'AddedDate': ago(1),
                                   'PwnCount': 1, 'DataClasses': ["Emails"], 'Description': ""}
    with fake(hibp.HaveIBeenPwnedBot, breaches=lambda: [breach("Ours", "example.com"), breach("Other", "a.com")]):
        job, _ = execute(hibp.NewBreachesJob, 7)
    assert {f['title']: f['criticity'] for f in job.findings} == {'Ours': "critical", 'Other': "info"}


def test_own_lookalikes(profile, data):
    la = import_module("jobs.lookalike")
    found = lambda *names: {'example.com': [{'domain': d, 'fuzzer': "tld-swap"} for d in names]}
    with patch.object(la.LookalikeBot, "lookalikes_from_list", lambda self, *d: found("example.org", "examp1e.com")):
        html, notified = run(la.LookalikeDomainsJob, data("example.com"))
        assert "examp1e.com" in html and "example.org" not in html and notified
    with patch.object(la.LookalikeBot, "lookalikes_from_list", lambda self, *d: found("example.org")):
        assert not run(la.LookalikeDomainsJob, data("example.com"))[1]


def test_subject_is_not_escaped():
    c = configparser.ConfigParser()
    c.read_dict({'test': {'hostname': "localhost", 'port': "25", 'from': "a@b.com", 'to': "c@d.com"}})
    with patch.object(base, "MAIL_CONFIG", c), patch.object(base, "MAIL_PROFILES", ["test"]), \
         patch.object(base, "send_mail") as send:
        base.email("test", [base.Section(base.escape("A&B - Risk score")), base.Text("body")])
        base.email_failure("a <&amp;>\nb", ValueError("x"))
    assert [c.args[2] for c in send.call_args_list] == ["A&B - Risk score", "Failed job: a <&amp;> b"]
