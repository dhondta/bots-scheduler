"""Tests for the module exposed to the jobs and for the configuration."""
import configparser
import pytest
from core import base
from core.config import database_config
from importlib import import_module
from ndscheduler import settings
from sqlalchemy.engine.url import make_url
from unittest.mock import MagicMock, patch


def run(cls, *args):
    return cls("job", "execution").run(*args)


@pytest.fixture
def data(tmp_path):
    def _write(content):
        path = tmp_path / "data.txt"
        path.write_text(content)
        return str(path)
    return _write


def test_read_entries(data):
    assert base.read_entries(data("# description\n1.2.3.4\n\n # not a comment\nabc \n")) == \
           ["1.2.3.4", "# not a comment", "abc"]


def test_meta_info_is_not_shared():
    sample = import_module("tests.samples.sample")
    assert sample.EntriesJob.meta_info()['job_class_string'] == "tests.samples.sample.EntriesJob"
    assert sample.FailingJob.meta_info()['job_class_string'] == "tests.samples.sample.FailingJob"


def test_report_from_tuple_with_title():
    html = run(import_module("tests.samples.sample").TokensJob, "a", "b")
    assert "<h2>Tokens</h2>" in html and "a|b" in html


def test_email():
    config = configparser.ConfigParser()
    config.read_string("[test]\nhostname=localhost\nport=25\nuser=me\npassword=50%off\nfrom=a@b.com\nto=c@d.com")
    base._load_mail_config(config, "test", "unknown")
    try:
        with patch.object(base, "send_mail") as send:
            for profile in base.MAIL_PROFILES:
                base.email(profile, [base.Section("Subject"), base.Text("body")])
        assert send.call_count == 1
        assert send.call_args.args[:3] == ("a@b.com", "c@d.com", "Subject")
        assert send.call_args.kwargs['auth'] == ("me", "50%off")
        assert send.call_args.kwargs['server'] == ("localhost", 25)
    finally:
        base._load_mail_config(None)


@pytest.mark.parametrize("dbms,cls", [("mysql", "DatastoreMysql"), ("postgresql", "DatastorePostgresql")])
def test_database_config(dbms, cls):
    config = configparser.ConfigParser()
    config.read_string("[prod]\nuser=me\npassword=p@ss/%:1\nhostname=db.example.com\nport=1234\ndatabase=scheduler")
    with patch.object(settings, "DATABASE_CONFIG_DICT", database_config(config, "prod", dbms)):
        url = make_url(getattr(import_module("ndscheduler.core.datastore.providers." + dbms), cls).get_db_url())
    assert (url.username, url.password, url.host, url.port, url.database) == \
           ("me", "p@ss/%:1", "db.example.com", 1234, "scheduler")


def test_table_names():
    from ndscheduler.core.datastore import tables
    from core import files
    assert [t.name for t in (tables.EXECUTIONS, tables.AUDIT_LOGS, tables.DATAFILES)] == \
           ["t_executions", "t_logs", "t_files"]


def test_shell_jobs():
    shell = import_module("jobs.shell")
    # documented as such ; these let the users of the WUI run commands
    assert not any(c.meta_info()['enabled'] for c in (shell.ShellCommand, shell.RawShellCommand))
    assert "&lt;b&gt;" in run(shell.ShellCommand, "echo", "<b>")
    assert "&lt;b&gt;" in run(shell.RawShellCommand, "echo '<b>'")


def bot(module, name, **methods):
    """Replace a bot of PyBots by a mock with only the real methods of this bot."""
    cls = getattr(module, name)
    mock = MagicMock(spec=cls)
    for method, function in methods.items():
        getattr(mock, method).side_effect = function
    mock.__enter__.return_value = mock
    return patch.object(module, name, return_value=mock)


def test_censys_jobs(data):
    censys, path = import_module("jobs.censys"), data("# IP addresses\n10.0.0.2\n10.0.0.1\n")
    with bot(censys, "CensysBot", hosts_from_ips=lambda *ips: {ip: {'Ports': "80"} for ip in ips}):
        html = run(censys.CensysHostsCheckJob, "id", "secret", path)
    assert html.index("10.0.0.1") < html.index("10.0.0.2") and "IP addresses" not in html
    with bot(censys, "CensysBot", hosts_from_certificates=lambda *d: {"www." + x: [{'Issuer': "me"}] for x in d}):
        assert "www.example.com" in run(censys.CensysHostsEnumeration, "id", "secret", data("example.com"))


def test_shodan_job(data):
    shodan = import_module("jobs.shodan")
    with bot(shodan, "ShodanBot", hosts_from_list=lambda *ips: {ip: {'ISP': "<script>"} for ip in ips}):
        html = run(shodan.ShodanHostsCheckJob, "key", data("# IP addresses\n10.0.0.1"))
    assert "10.0.0.1" in html and "&lt;script&gt;" in html and "IP addresses" not in html


def test_haveibeenpwned_jobs(data):
    hibp = import_module("jobs.haveibeenpwned")
    # all the domains shall be reported, not only the last one
    breach = lambda domain: {'Title': domain.upper(), 'Description': "See <a href=\"x\">R&amp;D</a>",
                             'BreachDate': "2020-01-01", 'AddedDate': "2020-01-02T00:00:00Z", 'PwnCount': 1,
                             'DataClasses': ["Emails"], 'IsVerified': True, 'IsFabricated': False, 'LogoPath': "x"}
    with bot(hibp, "HaveIBeenPwnedBot", breaches_from_list=lambda *d: {d[-1]: [breach(d[-1])]}):
        html = run(hibp.HaveIBeenPwnedJob, data("# emails\na@adobe.com\nb@adobe.com\nexample.com"))
    assert html.count("ADOBE.COM") == html.count("EXAMPLE.COM") == 1
    assert "See R&amp;D" in html and "Verified" in html
    with bot(hibp, "PwnedPasswordsBot", check_from_list=lambda *p: list(p)):
        html = run(hibp.PwnedPasswordsJob, data("# passwords\n<b>\n"))
    assert "<li>&lt;b&gt;</li>" in html and "passwords</li>" not in html


def test_haveibeensold_job(data):
    hibs = import_module("jobs.haveibeensold")
    with bot(hibs, "HaveIBeenSoldBot", check_from_list=lambda *e: list(e)):
        assert "a@b.com" in run(hibs.HaveIBeenSoldJob, data("a@b.com"))
        assert "None" in run(hibs.HaveIBeenSoldJob, data("# nothing"))


def test_nuclearleaks_job(data):
    nl = import_module("jobs.nuclearleaks")
    with bot(nl, "NuclearLeaksBot", breaches_from_list=lambda *d: {d[-1]: [{'database': d[-1], 'entries': 42}]}):
        html = run(nl.NuclearLeaksJob, data("a.com\nb.com"))
    assert "a.com" in html and "b.com" in html and "42" in html
