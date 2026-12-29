"""Tests for the module exposed to the jobs and for the configuration."""
import configparser
import os
import pytest
import socketserver
import subprocess
import sys
import threading
from core import base
from core.settings import database_url
from importlib import import_module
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


class SMTPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(b"220 ready\r\n")
        for line in iter(self.rfile.readline, b""):
            command = line.strip().upper()
            if command == b"DATA":
                self.wfile.write(b"354 go ahead\r\n")
                self.server.messages.append(b"".join(iter(self.rfile.readline, b".\r\n")))
            self.wfile.write(b"221 bye\r\n" if command == b"QUIT" else b"250 ok\r\n")
            if command == b"QUIT":
                return


def test_email_with_a_server():
    with socketserver.TCPServer(("127.0.0.1", 0), SMTPHandler) as server:
        server.messages = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        config = configparser.ConfigParser()
        config.read_dict({'test': {'hostname': "localhost", 'port': str(server.server_address[1]), 'from': "a@b.com",
                                   'security': "unencrypted", 'to': "c@d.com"}})
        with patch.object(base, "MAIL_CONFIG", config):
            base.email("test", [base.Section("Subject"), base.Text("body")])
        server.shutdown()
    message, = server.messages
    assert b"Subject: Subject" in message and b"text/html" in message


def test_email_in_a_new_process():
    # other modules used by the tests import those that send_mail of Tinyscript 2.0.0 forgot
    code = "from unittest.mock import patch\nfrom core import base\nwith patch('smtplib.SMTP') as smtp:\n" \
           "    base.send_mail('a@b.com', 'c@d.com', 'Subject', 'body', server=('localhost', 25))\n" \
           "assert smtp.return_value.sendmail.called"
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
    subprocess.run([sys.executable, "-c", code], env=dict(os.environ, PYTHONPATH=src), check=True)


@pytest.mark.parametrize("dbms", ["mysql", "postgresql"])
def test_database_url(dbms):
    config = configparser.ConfigParser()
    config.read_string("[prod]\nuser=me\npassword=p@ss/%:1\nhostname=db.example.com\nport=1234\ndatabase=scheduler")
    url = database_url(config, "prod", dbms)
    assert (url.username, url.password, url.host, url.port, url.database) == \
           ("me", "p@ss/%:1", "db.example.com", 1234, "scheduler")


def test_table_names():
    from core.datastore import Datastore
    d = Datastore()
    assert [t.name for t in (d.jobs_t, d.executions, d.audit_logs, d.datafiles)] == \
           ["t_jobs", "t_executions", "t_logs", "t_files"]


def test_shell_jobs():
    shell = import_module("jobs.shell")
    # documented as such ; these let the users of the WUI run commands
    assert not any(c.meta_info()['enabled'] for c in (shell.ShellCommand, shell.RawShellCommand))
    assert "&lt;b&gt;" in run(shell.ShellCommand, "echo", "<b>")
    assert "&lt;b&gt;" in run(shell.RawShellCommand, "echo '<b>'")


def bot(module, name, errors=None, **methods):
    """Replace a bot of PyBots by a mock with only the real methods of this bot."""
    cls = getattr(module, name)
    mock = MagicMock(spec=cls)
    mock.errors = errors or {}
    for method, function in methods.items():
        getattr(mock, method).side_effect = function
    mock.__enter__.return_value = mock
    return patch.object(module, name, return_value=mock)


def test_censys_jobs(data):
    censys, path = import_module("jobs.censys"), data("# IP addresses\n10.0.0.2\n10.0.0.1\n")
    with bot(censys, "CensysBot", hosts_from_ips=lambda *ips: {ip: {'Ports': "80"} for ip in ips}):
        html = run(censys.CensysHostsCheckJob, "token", path, "")
        censys.CensysBot.assert_called_once_with("token", None)
    assert html.index("10.0.0.1") < html.index("10.0.0.2") and "IP addresses" not in html
    with bot(censys, "CensysBot", hosts_from_certificates=lambda *d: {"www." + x: [{'Issuer': "me"}] for x in d}):
        assert "www.example.com" in run(censys.CensysHostsEnumeration, "token", data("example.com"), "org")
        censys.CensysBot.assert_called_once_with("token", "org")


def test_shodan_job(data):
    shodan = import_module("jobs.shodan")
    with bot(shodan, "ShodanBot", hosts_from_list=lambda *ips: {ip: {'ISP': "<script>"} for ip in ips}):
        html = run(shodan.ShodanHostsCheckJob, "key", data("# IP addresses\n10.0.0.1"))
    assert "10.0.0.1" in html and "&lt;script&gt;" in html and "IP addresses" not in html


def test_haveibeenpwned_jobs(data):
    hibp = import_module("jobs.haveibeenpwned")
    breach = lambda domain: {'Title': domain.upper(), 'Description': "See <a href=\"x\">R&amp;D</a>",
                             'BreachDate': "2020-01-01", 'AddedDate': "2020-01-02T00:00:00Z", 'PwnCount': 1,
                             'DataClasses': ["Emails"], 'IsVerified': True, 'IsFabricated': False, 'LogoPath': "x"}
    with bot(hibp, "HaveIBeenPwnedBot", breaches_from_list=lambda *d: {x.split("@")[-1]: [breach(x.split("@")[-1])] for x in d}):
        html = run(hibp.HaveIBeenPwnedJob, data("# emails\na@adobe.com\nb@adobe.com\nexample.com"))
    assert html.count("ADOBE.COM") == html.count("EXAMPLE.COM") == 1
    assert "See R&amp;D" in html and "Verified" in html
    with bot(hibp, "HaveIBeenPwnedBot", breaches_from_list=lambda *d: {x: [breach(x)] if x == "a.com" else [] for x in d}), \
         patch.object(base, "email") as email, patch.object(base, "MAIL_PROFILES", ["test"]):
        html = run(hibp.HaveIBeenPwnedJob, data("b.com"))
        assert "Nothing found" in html and not email.called  # no notification without breach
        html = run(hibp.HaveIBeenPwnedJob, data("a.com\nb.com"))
        assert "A.COM" in html and "b.com" not in html and email.called
    with bot(hibp, "PwnedPasswordsBot", check_from_list=lambda *p: list(p)):
        html = run(hibp.PwnedPasswordsJob, data("# passwords\n<b>\n"))
    assert "<li>&lt;b&gt;</li>" in html and "passwords</li>" not in html


def test_haveibeensold_job(data):
    hibs = import_module("jobs.haveibeensold")
    with bot(hibs, "HaveIBeenSoldBot", check_from_list=lambda *e: list(e)):
        assert "a@b.com" in run(hibs.HaveIBeenSoldJob, data("a@b.com"))
        assert "Nothing found" in run(hibs.HaveIBeenSoldJob, data("# nothing"))


def test_nuclearleaks_job(data):
    nl = import_module("jobs.nuclearleaks")
    with bot(nl, "NuclearLeaksBot", breaches_from_list=lambda *d: {x: [{'database': x, 'entries': 42}] for x in d}):
        html = run(nl.NuclearLeaksJob, data("a.com\nb.com"))
    assert "a.com" in html and "b.com" in html and "42" in html


def test_sort_hosts():
    hosts = ["b.com", "::1", "10.0.0.10", "a.com", "10.0.0.9"]
    assert list(base.sort_hosts(dict.fromkeys(hosts))) == ["10.0.0.9", "10.0.0.10", "::1", "a.com", "b.com"]


def test_findings():
    html = lambda *args: base.Report(*base.findings("Title", *args)).html()
    assert "color:green" in html({}).replace(" ", "") and "Could not be checked" not in html({}, {})
    partial = html([], {'<a>': "error"})
    assert "Nothing found" in partial and "green" not in partial and "&lt;a&gt;" in partial
    assert "color" not in base.Text("other").html()
    assert "Nothing found" not in html({'a': 1})


def test_jobs_of_the_bots_are_available():
    from core.scheduler import get_available_jobs
    jobs = {j['job_class_string']: j for j in get_available_jobs()}
    for name in ["abusech.AbuseCHFilesJob", "abusech.AbuseCHJob", "censys.CensysHostsCheckJob",
                 "censys.CensysHostsEnumeration", "defaultcredentials.DefaultCredentialsJob",
                 "dehashed.DeHashedDomainsJob", "dnsdb.DNSDBAddressesJob", "dnsdb.DNSDBSubdomainsJob",
                 "hunter.HunterEmailsJob", "intelx.IntelXDocumentsJob", "intelx.IntelXPhonebookJob",
                 "publicwww.PublicWWWJob", "pulsedive.PulsediveJob", "securitytrails.SecurityTrailsAddressesJob",
                 "securitytrails.SecurityTrailsSubdomainsJob", "wigle.WiGLENetworksJob",
                 "zoomeye.ZoomEyeHostsCheckJob", "domains.DomainExpirationJob", "domains.EmailProtectionJob",
                 "haveibeenpwned.NewBreachesJob", "haveibeenpwned.PwnedAccountsJob", "leakix.LeakIXSubdomainsJob",
                 "ransomwarelive.RansomwareCountryJob", "shodan.ShodanSubdomainsJob", "virustotal.VirusTotalFilesJob",
                 "virustotal.VirusTotalHostsJob", "vulnerabilities.NewExploitedVulnerabilitiesJob",
                 "vulnerabilities.ProductsVulnerabilitiesJob", "websites.CertificatesJob", "websites.SecurityHeadersJob",
                 "certspotter.CertSpotterCertificatesJob", "certspotter.CertSpotterHostsJob", "greynoise.GreyNoiseJob",
                 "internetdb.InternetDBJob", "leakix.LeakIXDomainsJob", "leakix.LeakIXHostsJob",
                 "lookalike.LookalikeDomainsJob", "netlas.NetlasHostsCheckJob",
                 "ransomwarelive.RansomwareRecentVictimsJob", "ransomwarelive.RansomwareVictimsJob",
                 "vulnerabilities.PackagesVulnerabilitiesJob", "vulnerabilities.VulnerabilitiesJob"]:
        arguments = jobs["jobs." + name]['arguments']
        # the optional arguments are the last ones, so that they can be left out when using the API
        optional = [a.get('optional', False) for a in arguments]
        assert optional == sorted(optional) and all(a['type'] == "string" for a in arguments if a.get('optional'))


def test_abusech_job(data):
    abusech = import_module("jobs.abusech")
    found = {'urls': [{'url': "http://bad.com/<x>", 'url_status': "online", 'tags': None}],
             'iocs': [{'ioc': "bad.com:80", 'malware_printable': "Emotet", 'confidence_level': 75}]}
    with bot(abusech, "AbuseCHBot", {'b.com': "not checked"}, hosts_from_list=lambda *h: {h[0]: found}):
        html = run(abusech.AbuseCHJob, "key", data("bad.com\nb.com"))
    assert "http://bad.com/&lt;x&gt;" in html and "Emotet" in html and "not checked" in html


def test_certspotter_jobs(data):
    cs, days = import_module("jobs.certspotter"), []
    cert = {'id': "1", 'names': ["a.com", "www.a.com"], 'issuer': "CA", 'revoked': None,
            'not_before': "2026-01-01T00:00:00Z", 'not_after': "2026-02-01T00:00:00Z"}
    certificates = lambda *d, **kw: days.append(kw['days']) or {d[0]: [cert, dict(cert, not_before="2026-01-02")]}
    with bot(cs, "CertSpotterBot", certificates_from_list=certificates, names_from_list=lambda *d: {d[0]: ["w.a.com"]}):
        html = run(cs.CertSpotterCertificatesJob, data("a.com"), 7, "")
        assert "a.com, www.a.com" in html and html.index("2026-01-02") < html.index("2026-01-01") and days == [7]
        assert "w.a.com" in run(cs.CertSpotterHostsJob, data("a.com"))
        cs.CertSpotterBot.assert_called_with(None)


def test_greynoise_job(data):
    gn = import_module("jobs.greynoise")
    found = {'10.0.0.1': {'ip': "10.0.0.1", 'noise': True, 'classification': "malicious", 'last_seen': "2026-01-01"}}
    with bot(gn, "GreyNoiseBot", scanners_from_list=lambda *ips: found):
        html = run(gn.GreyNoiseJob, data("10.0.0.0/30"))
    assert "malicious" in html and "Last seen" in html


def vulnerability(id, **kwargs):
    return dict({'id': id, 'cve': id, 'exploited': False, 'ransomware': False, 'epss': None, 'cvss': None,
                 'severity': None, 'summary': None, 'action': None}, **kwargs)


def test_internetdb_job(data):
    from pybots.core.utils.api import APIError
    db, path = import_module("jobs.internetdb"), data("10.0.0.0/30")
    host = {'ports': [443, 22], 'hostnames': [], 'cpes': ["cpe:/a:x"], 'tags': [],
            'vulns': ["CVE-2020-0001", "MS15-034"]}
    hosts, asked = {'10.0.0.2': host, '10.0.0.1': host}, []
    def risk(*cves, details):
        asked.extend(cves)
        return [vulnerability(c, exploited=True, epss=.5) for c in cves]
    with bot(db, "InternetDBBot", hosts_from_list=lambda *ips: hosts):
        with bot(db, "VulnBot", from_list=risk):
            html = run(db.InternetDBJob, path)
        assert "22, 443" in html and "10.0.0.1, 10.0.0.2" in html and "50.0%" in html and asked == ["CVE-2020-0001"]
        assert html.index("CVE-2020-0001") < html.index("MS15-034")
        with bot(db, "VulnBot", from_list=APIError("No service responds")):
            html = run(db.InternetDBJob, path)
        assert "22, 443" in html and "CVE-2020-0001" in html and "No service responds" in html
    with bot(db, "InternetDBBot", hosts_from_list=lambda *ips: {}), patch.object(db, "VulnBot") as vulns:
        assert "Nothing found" in run(db.InternetDBJob, path) and not vulns.called


def test_leakix_jobs(data):
    leakix = import_module("jobs.leakix")
    service = {'ip': "10.0.0.1", 'host': "a.com", 'port': "443", 'protocol': "https", 'event_source': "HttpPlugin",
               'time': "2026-01-01T00:00:00Z", 'summary': "secret-summary", 'service': {
                   'software': {'name': "nginx", 'version': "1.19.0"}, 'credentials': {'password': "secret-password"}}}
    leak = dict(service, event_source="GitConfig", leak={'severity': "high", 'dataset': {'rows': 0, 'files': 3}})
    found = {'services': [service, dict(service, time="2025-01-01T00:00:00Z")], 'leaks': [leak]}
    with bot(leakix, "LeakIXBot", hosts_from_list=lambda *h: {h[0]: found},
             domains_from_list=lambda *d: {d[0]: {'services': [], 'leaks': [{}]}}):
        html = run(leakix.LeakIXHostsJob, "key", data("10.0.0.1"))
        assert "nginx 1.19.0" in html and "GitConfig" in html and "high" in html and "secret" not in html
        assert "2025-01-01" not in html  # same service, seen before
        assert "Leaks" in run(leakix.LeakIXDomainsJob, "key", data("a.com"))


def test_lookalike_job(data):
    la = import_module("jobs.lookalike")
    found = [{'domain': "examp1e.com", 'fuzzer': "homoglyph", 'dns_a': ["10.0.0.1"], 'dns_mx': ["mx.com"],
              'dns_ns': ["!ServFail"]}]
    with bot(la, "LookalikeBot", lookalikes_from_list=lambda *d: {d[0]: found}):
        html = run(la.LookalikeDomainsJob, data("example.com"))
    assert "examp1e.com" in html and "10.0.0.1" in html and "mx.com" in html and "ServFail" not in html


def test_netlas_job(data):
    netlas = import_module("jobs.netlas")
    with bot(netlas, "NetlasBot", hosts_from_list=lambda *h: {x: {'Ports': "80/http"} for x in h}):
        html = run(netlas.NetlasHostsCheckJob, data("a.com\n10.0.0.1"), "key")
        netlas.NetlasBot.assert_called_once_with("key")
    assert html.index("10.0.0.1") < html.index("a.com")


def test_ransomwarelive_jobs(data):
    rl = import_module("jobs.ransomwarelive")
    victims = lambda *names: {names[0]: [{'victim': "ACME <Corp>", 'domain': None, 'group': "payload",
                                          'attackdate': "2026-12-28T12:58:19+00:00", 'discovered': None}]}
    with bot(rl, "RansomwareLiveBot", recent_victims=victims, victims_from_list=victims):
        for cls in (rl.RansomwareRecentVictimsJob, rl.RansomwareVictimsJob):
            html = run(cls, data("acme"))
            assert "ACME &lt;Corp&gt;" in html and "payload" in html and "2026-12-28<" in html


def test_vulnerabilities_jobs(data):
    vulns = import_module("jobs.vulnerabilities")
    for exploited in (True, False):
        found = [vulnerability("CVE-2020-0001", exploited=exploited, ransomware=exploited, cvss=9.8,
                               severity="CRITICAL")]
        with bot(vulns, "VulnBot", {'EPSS': "down"}, from_list=lambda *cves: found), \
             patch.object(base, "email") as email, patch.object(base, "MAIL_PROFILES", ["test"]):
            html = run(vulns.VulnerabilitiesJob, data("CVE-2020-0001"))
            assert email.called == exploited  # only notified when a vulnerability is exploited
        assert "9.8 - Critical" in html and "down" in html and "Required action" not in html
        assert ("By ransomware" in html) == exploited


def test_packages_job(data):
    vulns, asked = import_module("jobs.vulnerabilities"), []
    def packages(*args, ecosystem):
        asked.append((args, ecosystem))
        return [vulnerability("GHSA-1", packages={'a==1.0': ["1.1", "2.0"], 'b==2': []})]
    path = data("a[x]==1.0 ; python_version > '3'\nb == 2 \\\n    --hash=sha256:aa\nc>=1\nd==1.*\ne===1\n-r f.txt\n"
                "@scope/g==1.0.0-rc.1 # comment\nh==1.0,<2\n")
    with bot(vulns, "VulnBot", from_packages=packages):
        html = run(vulns.PackagesVulnerabilitiesJob, path)
        run(vulns.PackagesVulnerabilitiesJob, path, "npm")
    assert asked == [(("a==1.0", "b==2", "@scope/g==1.0.0-rc.1"), e) for e in ("PyPI", "npm")]
    assert "a==1.0 (fixed in 1.1, 2.0), b==2" in html and html.count("no exact version") == 5
