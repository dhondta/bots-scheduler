"""Tests for the jobs that do not only rely on a bot of PyBots, using simulated or local services."""
import json
import pytest
import ssl
import threading
from core import base
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib import import_module
from io import BytesIO
from pybots.core.utils.api import APIError
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

NOW = datetime.now(timezone.utc)


def ago(days, fmt="%Y-%m-%dT%H:%M:%SZ"):
    return (NOW - timedelta(days=days)).strftime(fmt)


def run(cls, *args):
    """Run a job, returning its report and whether it sends a notification."""
    with patch.object(base, "email") as email, patch.object(base, "MAIL_PROFILES", ["test"]):
        return cls("job", "execution").run(*args), email.called


@pytest.fixture
def data(tmp_path):
    def _write(*lines):
        path = tmp_path / "data.txt"
        path.write_text("\n".join(lines))
        return str(path)
    return _write


def fail(code, message="error"):
    def _fail(*args, **kwargs):
        raise APIError(message, code)
    return _fail


def answers(values):
    """Make an API call from the results by item ; an exception is raised."""
    def _call(item, **kwargs):
        r = values[item]
        if isinstance(r, Exception):
            raise r
        return r
    return _call


def fake(cls, **attributes):
    """Replace some API calls of a bot, keeping its other features."""
    return patch.multiple(cls, create=True, **{k: v if isinstance(v, SimpleNamespace) else staticmethod(v)
                                               for k, v in attributes.items()})


def test_check_each():
    results, errors = base.check_each(lambda x: 1 // len(x) if x != "bad" else int(x), ["a", "bad", "a"])
    assert results == {'a': 1} and list(errors) == ["bad"]


def test_abusech_files_job(data):
    abusech = import_module("jobs.abusech")
    payloads = {'aa': {'signature': "Emotet", 'file_type': "exe"}, 'bb': {}, 'zz': {}}
    iocs = {'aa': [], 'bb': [{'ioc': "bad.com", 'malware_printable': "Qakbot"}], 'zz': []}
    with fake(abusech.AbuseCHBot, urlhaus=SimpleNamespace(lookup=SimpleNamespace(payload=payloads.get)),
              threatfox=SimpleNamespace(hash=iocs.get), __init__=lambda *a: None, __exit__=lambda *a: None):
        html, notified = run(abusech.AbuseCHFilesJob, "key", data("aa", "bb", "zz"))
    assert "Emotet" in html and "Qakbot" in html and "bad.com" in html and "zz" not in html and notified


def test_haveibeenpwned_new_breaches():
    hibp = import_module("jobs.haveibeenpwned")
    breach = lambda title, added: {'Title': title, 'Domain': "a.com", 'BreachDate': "2020-01-01", 'AddedDate': added,
                                   'PwnCount': 1, 'DataClasses': ["Emails"], 'Description': "<b>x</b>"}
    with fake(hibp.HaveIBeenPwnedBot, breaches=lambda: [breach("OLD", ago(10)), breach("NEW", ago(1))]):
        html, notified = run(hibp.NewBreachesJob, 7)
        assert "NEW" in html and "OLD" not in html and notified
        assert not run(hibp.NewBreachesJob, .5)[1]


def test_haveibeenpwned_accounts(data):
    hibp = import_module("jobs.haveibeenpwned")
    breaches = {'a@b.com': [{'Title': "Adobe", 'BreachDate': "2020-01-01", 'DataClasses': ["Emails"]}], 'c@d.com': [],
                'e@f.com': APIError("too many requests", 429), 'g@h.com': []}
    with fake(hibp._Bot, breachedaccount=answers(breaches), pasteaccount=lambda e: []), \
         patch.object(hibp.PwnedAccountsJob, "delay", 0):
        html, _ = run(hibp.PwnedAccountsJob, "key", data(*breaches))
    assert "Adobe" in html and "c@d.com" not in html and "too many requests" in html and "not checked" in html


def test_dehashed_job(data):
    dehashed = import_module("jobs.dehashed")
    entries = [{'email': ["me@a.com"], 'password': ["s3cret"], 'database_name': "Adobe"},
               {'email': ["you@a.com"], 'hashed_password': ["abcdef"]}]
    with fake(dehashed._Bot, search=SimpleNamespace(domain=lambda d, size: entries)), \
         patch.object(dehashed, "MAX_ENTRIES", 2):
        html, _ = run(dehashed.DeHashedDomainsJob, "key", data("a.com"))
    assert "me@a.com" in html and "Hash leaked" in html and "s3cret" not in html and "abcdef" not in html
    assert "only the first 2 entries" in html


def test_leakix_and_shodan_subdomains(data):
    leakix, shodan = import_module("jobs.leakix"), import_module("jobs.shodan")
    with fake(leakix.LeakIXBot, subdomains=lambda d: [{'subdomain': "www." + d, 'last_seen': "2026-01-02T00:00:00Z"}]):
        html, _ = run(leakix.LeakIXSubdomainsJob, "key", data("a.com"))
    assert "www.a.com" in html and "2026-01-02<" in html
    records = {'data': [{'subdomain': "", 'type': "MX", 'value': "mx.b.com"}, {'subdomain': "vpn", 'type': "A"}]}
    with fake(shodan._Bot, info=lambda: None, dns=SimpleNamespace(domain=lambda d: records)):
        html, _ = run(shodan.ShodanSubdomainsJob, "key", data("a.com"))
    assert "vpn.a.com" in html and "mx.b.com" in html and ">a.com<" in html


def test_virustotal_jobs(data):
    vt = import_module("jobs.virustotal")
    report = {'detected_urls': [{'url': "http://bad/", 'positives': 3, 'total': 90}]}
    files = {'aa': {'response_code': 0}, 'bb': {'positives': 0}, 'cc': {'positives': 5, 'total': 70, 'scans': {
        'x': {'result': "Trojan"}, 'y': {'result': None}}}}
    with fake(vt._Bot, ip=SimpleNamespace(report=answers({'10.0.0.1': report})), file=SimpleNamespace(report=files.get),
              domain=SimpleNamespace(report=answers({'a.com': {}, 'b.com': APIError("limit", 204)}))):
        html, _ = run(vt.VirusTotalHostsJob, "key", data("10.0.0.1", "a.com", "b.com"))
        assert "http://bad/" in html and "3/90" in html and "a.com" not in html and "limit" in html
        html, _ = run(vt.VirusTotalFilesJob, "key", data(*files))
        assert "5/70" in html and "Trojan" in html and "aa" not in html and "bb" not in html


def test_hunter_job(data):
    hunter = import_module("jobs.hunter")
    email = lambda i, d: {'value': "u%d@%s" % (i, d), 'confidence': 90, 'sources': [{'uri': "http://src"}]}
    with fake(hunter.HunterBot, domain=lambda d, limit, offset: {
            'emails': [email(i, d) for i in range(offset, {'a.com': 50, 'b.com': 3, 'c.com': 0}[d])][:limit]}):
        html, notified = run(hunter.HunterEmailsJob, "key", data("a.com", "b.com", "c.com"), 10)
    assert "u9@a.com" in html and "u10@a.com" not in html and "u2@b.com" in html and "90%" in html and notified
    assert html.count("only the first 10 addresses") == 1 and "http://src" in html and "c.com" not in html


def test_securitytrails_jobs(data):
    st = import_module("jobs.securitytrails")
    record = lambda ip, last: {'first_seen': "2020-01-01", 'last_seen': last, 'organizations': ["Org"],
                               'values': [{'ip': ip}]}
    history = SimpleNamespace(dns=lambda h, t, p: {'records': [record("10.0.0.1", "2021"), record("10.0.0.2", "2026")]})
    names = {'a.com': ["www.a.com"], 'b.com': APIError("quota", 429)}
    with fake(st.SecurityTrailsBot, subdomains=answers(names), history=history):
        html, notified = run(st.SecurityTrailsSubdomainsJob, "key", data("a.com", "b.com"))
        assert "www.a.com" in html and "quota" in html and notified
        html, _ = run(st.SecurityTrailsAddressesJob, "key", data("www.a.com"))
        assert 0 < html.index("10.0.0.2") < html.index("10.0.0.1") and "Org" in html


def test_intelx_jobs(data):
    intelx, asked = import_module("jobs.intelx"), {}
    def search(term, limit, **dates):
        asked.update(dates)
        return [{'systemid': "id1", 'name': "<b>dump", 'date': "2026-01-02T03:04:05Z", 'bucket': "pastes"},
                {'systemid': "id2"}] if term == "a.com" else []
    book = lambda d, target, limit: [{'selectorvalue': {'emails': "me@", 'domains': "vpn."}[target] + d}]
    with fake(intelx.IntelXBot, search=search, phonebook=book):
        html, notified = run(intelx.IntelXDocumentsJob, "key", data("a.com", "b.com"), 2)
        assert "did=id1" in html and "&lt;b&gt;dump" in html and "2026-01-02<" in html and "Untitled" in html
        assert "b.com" not in html and "only the first" not in html and notified
        start, end = [datetime.strptime(asked[k], "%Y-%m-%d %H:%M:%S") for k in ["date_from", "date_to"]]
        assert end - start == timedelta(days=2)
        html, _ = run(intelx.IntelXPhonebookJob, "key", data("a.com"))
        assert "me@a.com" in html and "vpn.a.com" in html
        with patch.object(intelx, "MAX_RESULTS", 1):
            html, _ = run(intelx.IntelXPhonebookJob, "key", data("a.com"))
            assert "a.com (hosts)" in html and "only the first 1 results" in html


def test_zoomeye_job(data):
    zoomeye = import_module("jobs.zoomeye")
    service = {'port': 443, 'service': "https", 'product': "nginx"}
    with fake(zoomeye.ZoomEyeBot, search=lambda q, **kwargs: {'data': [service] if q == 'ip="10.0.0.1"' else []}):
        html, notified = run(zoomeye.ZoomEyeHostsCheckJob, "key", data("10.0.0.0/30"))
    assert "443/https" in html and "10.0.0.1" in html and "10.0.0.2" not in html and notified


def test_dnsdb_jobs(data):
    dnsdb, asked = import_module("jobs.dnsdb"), []
    def lookup(entry, days, limit):
        asked.append((entry, days))
        return [{'rrname': "_WILDCARD_.a.com.", 'rrtype': "A", 'time_first': 86400, 'time_last': 86400 * 9},
                {'rrname': "_WILDCARD_.a.com.", 'rrtype': "MX", 'zone_time_first': 86400 * 3,
                 'zone_time_last': 86400 * 4}]
    with fake(dnsdb.DNSDBBot, rrset=lookup, rdata=SimpleNamespace(ip=lookup)):
        html, notified = run(dnsdb.DNSDBSubdomainsJob, "key", data("a.com"), 7)
        assert ">*.a.com<" in html and "A, MX" in html and "1970-01-02" in html and "1970-01-10" in html and notified
        with patch.object(dnsdb, "MAX_RECORDS", 2):
            assert "only the first 2 records" in run(dnsdb.DNSDBAddressesJob, "key", data("10.0.0.0/8"), 1)[0]
    assert asked == [("*.a.com", 7), ("10.0.0.0/8", 1)]


def test_pulsedive_job(data):
    pulsedive = import_module("jobs.pulsedive")
    found = {'10.0.0.1': {'risk': "high", 'threats': [{'name': "Zeus"}, {'name': "Ryuk"}]}, 'a.com': {'risk': "none"},
             'b.com': {}}
    with fake(pulsedive.PulsediveBot, indicator=answers(found)):
        html, notified = run(pulsedive.PulsediveJob, data(*found))
        assert "Zeus, Ryuk" in html and "a.com" not in html and "b.com" not in html and notified
        html, notified = run(pulsedive.PulsediveJob, data("a.com"))
        assert "green" in html and not notified


def test_publicwww_job(data):
    pw = import_module("jobs.publicwww")
    found = {'"UA-1"': {'total': 5, 'results': [{'url': "https://copy.com/", 'rank': 9}]}, 'none': {'total': 0},
             'cut': {'total': 1, 'truncated': True, 'results': [{'domain': "cut.com"}]}}
    with fake(pw._Bot, search=answers(found)):
        html, notified = run(pw.PublicWWWJob, "token", data(*found))
        assert "https://copy.com/" in html and "only the first 1 websites of 5" in html and notified
        assert "cut.com" in html and "some websites are missing" in html
        html, notified = run(pw.PublicWWWJob, "token", data("none"))
        assert "Nothing found" in html and not notified


def test_wigle_job(data):
    wigle, asked = import_module("jobs.wigle"), []
    network = {'netid': "0A:2C:EF:3D:25:1B", 'encryption': "none", 'trilat': 50.8, 'trilong': 4.3, 'city': "Brussels",
               'country': "BE", 'road': None, 'lasttime': "2026-01-02T03:00:00.000Z"}
    def search(**filters):
        asked.append(filters)
        return {'totalResults': 3, 'results': [network]} if filters['ssid'] == "Net" else {'totalResults': 0}
    with fake(wigle._Bot, search=search):
        html, notified = run(wigle.WiGLENetworksJob, "name", "token", data("Net"), 7, " be")
        assert "0A:2C:EF:3D:25:1B" in html and "Brussels, BE" in html and "50.8, 4.3" in html and notified
        assert "only the first 1 networks of 3" in html and "2026-01-02<" in html
        assert not run(wigle.WiGLENetworksJob, "name", "token", data("Other"), 7)[1]
    assert (asked[0]['country'], asked[1]['country']) == ("BE", None)
    assert asked[0]['lasttime'][:8] == ago(7, "%Y%m%d")


def test_ransomwarelive_country():
    rl = import_module("jobs.ransomwarelive")
    victims = [{'post_title': "NEW", 'group_name': "g", 'website': "n.be", 'discovered': ago(1)},
               {'post_title': "OLD", 'discovered': ago(9, "%Y-%m-%d %H:%M:%S.000")}]
    with fake(rl.RansomwareLiveBot, country=lambda c: victims):
        html, notified = run(rl.RansomwareCountryJob, " BE", 7)
        assert "NEW" in html and "n.be" in html and "OLD" not in html and "only the last" not in html and notified
        assert "only the last 2 victims" in run(rl.RansomwareCountryJob, "BE", 30)[0]


def test_vulnerabilities_of_products(data):
    vulns = import_module("jobs.vulnerabilities")
    entry = lambda cve, vendor, product, days: {'cveID': cve, 'vendorProject': vendor, 'product': product,
                                                'dateAdded': ago(days, "%Y-%m-%d")}
    catalog = [entry("CVE-1", "Cisco", "IOS XE", 1), entry("CVE-2", "Cisco", "ASA", 1),
               entry("CVE-3", "Cisco", "IOS", 90), entry("CVE-4", "Microsoft", "Windows", 1)]
    with fake(vulns.KEVAPI, catalog=lambda: catalog):
        html, notified = run(vulns.NewExploitedVulnerabilitiesJob, data("cisco ios", "window", "--"), 7)
        assert [c for c in ("CVE-1", "CVE-2", "CVE-3", "CVE-4") if c in html] == ["CVE-1"] and notified
    found = {'http_server': [{'cve_id': "CVE-5", 'epss': .5, 'kev': True}], 'other': APIError("x", 404)}
    with fake(vulns._CVEDB, product=answers(found)):
        html, _ = run(vulns.ProductsVulnerabilitiesJob, data("HTTP Server", "other"))
        assert "CVE-5" in html and "50.0%" in html and "unknown product" in html


def test_default_credentials_job(data):
    dc = import_module("jobs.defaultcredentials")
    def source(credentials):
        api = SimpleNamespace(credentials=credentials)
        class _Source:
            __enter__, __exit__ = lambda self: api, lambda self, *args: None
        return _Source
    row = lambda field: {'data': [{'name': "ASA", field: "admin", 'password': "<b>"}, {'name': "empty", field: ""}]}
    missing = answers({'cisco': row("user-id"), 'x': APIError("vendor 'x' does not exist")})
    sources = {'A': source(lambda v: row("user") if v == "cisco" else {'data': []}), 'B': source(missing),
               'C': source(fail(403, "blocked"))}
    with patch.object(dc, "SOURCES", sources):
        html, _ = run(dc.DefaultCredentialsJob, data("cisco", "x"))
        assert "A, B" in html and "&lt;b&gt;" in html and "empty" not in html and "blocked" in html
    with patch.object(dc, "SOURCES", {'C': sources['C']}), pytest.raises(APIError):
        run(dc.DefaultCredentialsJob, data("cisco"))


def test_domain_expiration_job(data):
    domains = import_module("jobs.domains")
    def rdap(request, timeout):
        name = request.full_url.rsplit("/", 1)[1]
        if name == "none.be":
            raise HTTPError(request.full_url, 404, "Not Found", {}, None)
        days = {'soon.com': -5, 'late.com': -300, 'xn--9ca.com': 3}.get(name)
        return BytesIO(json.dumps({'events': [{'eventAction': "registration", 'eventDate': "2000-01-01T00:00:00Z"}] + (
            [{'eventAction': "expiration", 'eventDate': ago(days)}] if days else [])}).encode())
    with patch.object(domains, "urlopen", rdap):
        html, notified = run(domains.DomainExpirationJob, data("soon.com", "late.com", "nodate.com", "none.be"), 30)
        assert html.count("Expires soon") == 1 and notified and html.index("soon.com") < html.index("late.com")
        assert "does not provide the expiration date" in html and "not registered" in html
        assert "Expired" in run(domains.DomainExpirationJob, data("\u00e9.com"), 30)[0]
        assert not run(domains.DomainExpirationJob, data("late.com"), 30)[1]


@pytest.mark.parametrize("spf, dmarc, problems", [
    (["v=spf1 -all"], ["v=DMARC1; p=reject"], []),
    (["v=spf1 redirect=_spf.a.com", "other"], ["v=DMARC1;p=quarantine"], []),
    ([], [], ["no SPF record", "no DMARC record"]),
    (["v=spf1 +all"], ["v=DMARC1; p=none; sp=reject"], ["SPF allows any server", "DMARC does not block"]),
    (["v=spf1 mx", "v=spf10"], ["v=DMARC1; p=reject"], ["SPF does not reject"]),
    (["v=spf1 -all"] * 2, ["v=DMARC1; p=reject"] * 2, ["multiple SPF", "multiple DMARC"]),
])
def test_email_protection_job(data, spf, dmarc, problems):
    domains = import_module("jobs.domains")
    def resolve(name, rtype, lifetime):
        if name == "missing.com":
            raise domains.NXDOMAIN
        if rtype == "MX":
            raise domains.NoAnswer
        return [SimpleNamespace(strings=[t[:5].encode(), t[5:].encode()])
                for t in (dmarc if name.startswith("_dmarc.") else spf)]
    with patch.object(domains, "resolve", resolve):
        html, notified = run(domains.EmailProtectionJob, data("a.com", "missing.com"))
    assert all(p in html for p in problems) and notified == bool(problems) and "does not exist" in html


@pytest.fixture
def server(tmp_path):
    """Local web server, using TLS if a number of days of validity of its certificate is given."""
    servers = []
    def _start(headers=(), days=None):
        class _Handler(BaseHTTPRequestHandler):
            server_version, sys_version = "test", ""
            def do_GET(self):
                self.send_response(404)
                for h in headers:
                    self.send_header(*h)
                self.end_headers()
            def log_message(self, *args):
                pass
        s = HTTPServer(("127.0.0.1", 0), _Handler)
        if days is not None:
            from cryptography import x509
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import ec
            key = ec.generate_private_key(ec.SECP256R1())
            name = x509.Name.from_rfc4514_string("CN=test-%d" % s.server_port)
            cert = x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()) \
                .serial_number(1).not_valid_before(NOW - timedelta(days=100)) \
                .not_valid_after(NOW + timedelta(days=days, hours=1)) \
                .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), False) \
                .add_extension(x509.BasicConstraints(True, None), True).sign(key, hashes.SHA256())
            pem = tmp_path / ("%d.pem" % s.server_port)
            pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(pem)
            s.socket = context.wrap_socket(s.socket, server_side=True)
        s.handle_error = lambda *args: None  # refused certificates
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        return s.server_port
    yield _start
    for s in servers:
        s.shutdown()
        s.server_close()


def test_certificates_job(data, server, tmp_path, monkeypatch):
    websites = import_module("jobs.websites")
    good, soon, expired = server(days=60), server(days=5), server(days=-2)
    path = data(*["localhost:%d" % p for p in (good, soon, expired)] + ["http://bad/", "localhost:1"])
    html, notified = run(websites.CertificatesJob, path, 30)
    assert html.lower().count("self-signed") + html.lower().count("self signed") >= 2 and "Expired" in html and notified
    assert "bad server" in html
    # the same certificates, now trusted
    trusted = tmp_path / "ca.pem"
    pems = [(tmp_path / ("%d.pem" % p)).read_text() for p in (good, soon)]
    trusted.write_text("".join(p.split("-----BEGIN PRIVATE")[0] for p in pems))
    monkeypatch.setenv("SSL_CERT_FILE", str(trusted))
    html, notified = run(websites.CertificatesJob, data("localhost:%d" % good, "localhost:%d" % soon), 30)
    assert html.count("Expires soon") == 1 and "igned" not in html and notified
    assert not run(websites.CertificatesJob, data("localhost:%d" % good), 30)[1]


def test_security_headers_job(data, server):
    websites = import_module("jobs.websites")
    url = "http://127.0.0.1:%d/" % server([("X-Powered-By", "PHP/5.4"), ("X-Content-Type-Options", "nosniff"),
                                           ("Content-Security-Policy", "frame-ancestors 'none'")])
    html, notified = run(websites.SecurityHeadersJob, data(url, "file:///etc/passwd"))
    assert "not redirected to HTTPS" in html and "PHP/5.4" in html and "no Referrer-Policy" in html and notified
    assert "clickjacking" not in html and "no X-Content-Type-Options" not in html
    assert "bad URL" in html and "root:" not in html
