"""Tests for the profile of the organization and its use by the jobs."""
import configparser
import os
import pytest
from core import base
from core.organization import SECTORS, Organization
from importlib import import_module
from unittest.mock import patch
from .test_jobs import ago, answers, data, fake, run

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILE = {'name': "ACME 100% <&>", 'aliases': "Acmesoft, Road Runner Ltd", 'domains': "Example.com,\nexample.org.",
           'sectors': "healthcare, Retail", 'countries': "be, FR"}


def config(**fields):
    c = configparser.ConfigParser()
    c.read_dict({'organization': {k: v.replace("%", "%%") for k, v in fields.items()}})
    return c


@pytest.fixture
def profile():
    base.organization.load(config(**PROFILE))
    yield base.organization
    base.organization.load()


def test_empty_profile():
    c = configparser.ConfigParser()
    c.read(os.path.join(ROOT, "conf", "organization.ini.template"))
    for organization in [Organization(), base.organization]:
        organization.load(c)
        assert not any([organization.name, organization.aliases, organization.domains, organization.sectors,
                        organization.countries])
        assert not organization.owns("example.com") and not organization.owns(None)
        assert not organization.is_named("ACME") and not organization.is_named("")
        assert not organization.in_sector("Healthcare") and not organization.in_country("")


def test_template_lists_the_sectors():
    for path in [("conf", "organization.ini.template"), ("docs", "pages", "server.md")]:
        with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
            text = f.read()
        assert all(s in text for s in SECTORS)


def test_profile():
    o, c = Organization(), configparser.ConfigParser()
    c.read_string("[organization]\nname = ACME 100%\n")  # not an interpolation
    o.load(c)
    assert o.name == "ACME 100%"
    o.load(config(**PROFILE))
    assert o.domains == ["example.com", "example.org"] and o.countries == ["BE", "FR"]
    assert o.owns("example.com") and o.owns("WWW.example.org.") and not o.owns("badexample.com")
    assert not o.owns("example.com.evil.net")
    assert o.is_named("the road runner LTD") and o.is_named("Acmesoft") and not o.is_named("Acmesoftware")
    assert o.in_sector("Healthcare") and o.in_sector("Retail & E-Commerce") and not o.in_sector("Technology")
    assert o.in_country("be") and not o.in_country("US")


@pytest.mark.parametrize("field,value", [
    ("domains", "https://example.com"), ("domains", "example"), ("sectors", "magic"), ("countries", "Belgium"),
    ("sector", "healthcare"),
])
def test_bad_profile(field, value):
    o = Organization()
    o.load(config(name="ACME"))
    with pytest.raises(ValueError):
        o.load(config(**{field: value}))
    assert o.name == "ACME"


def victims():
    return [{'victim': name, 'domain': domain, 'group': "g", 'activity': activity, 'country': country,
             'discovered': ago(age)} for name, domain, activity, country, age in [
        ("Hospital", "h.be", "Healthcare", "BE", 1), ("Shop", "s.us", "Retail & E-Commerce", "US", 1),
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
        profile.load()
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
