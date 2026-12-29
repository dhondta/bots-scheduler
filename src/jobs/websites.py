"""Jobs to check websites and other servers using TLS."""
import socket
import ssl
from botscheduler import *
from cryptography import x509
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


TIMEOUT = 15  # seconds


def _certificate(server):
    """ Get the certificate of a server, given as "host" or "host:port", and why it is not trusted, if relevant. """
    parts, problem = urlsplit("//" + server.strip()), ""
    if not parts.hostname or parts.path:
        raise ValueError("bad server, should be 'host' or 'host:port'")
    for verify in [True, False]:
        context = ssl.create_default_context()
        if not verify:  # only for reading the certificate, nothing is sent to the server
            context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        try:
            with socket.create_connection((parts.hostname, parts.port or 443), TIMEOUT) as s, \
                 context.wrap_socket(s, server_hostname=parts.hostname) as tls:
                return x509.load_der_x509_certificate(tls.getpeercert(True)), problem
        except ssl.SSLCertVerificationError as e:
            problem = (e.verify_message or str(e)).rstrip(".")
    raise ValueError("could not get the certificate")


class CertificatesJob(JobBase):
    info = {
        'job_class_name': "Websites - TLS certificates check",
        'criticity':      "high",
        'notes':          "This will check the certificates of the servers of the provided file. A notification is "
                          "only sent when a certificate is not valid or expires within the given number of days.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of servers (host or host:port)'},
                           {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90}],
    }

    @report
    def run(self, servers_path, days, **kwargs):
        certificates, errors = check_each(_certificate, read_entries(servers_path))
        now, self._data = datetime.now(timezone.utc), []
        for server, (c, problem) in sorted(certificates.items(), key=lambda x: x[1][0].not_valid_after_utc):
            left, problems = (c.not_valid_after_utc - now).days, [problem.capitalize()] if problem else []
            if left <= days and "expired" not in problem:
                problems.append("Expired" if left < 0 else "Expires soon")
            self._data.append(OrderedDict([
                ('Server', server), ('Expiration', c.not_valid_after_utc.strftime("%Y-%m-%d")), ('Days left', left),
                ('Issuer', c.issuer.rfc4514_string()),
                ('Problem', ", ".join(problems)),
            ]))
        self._notify = any(d['Problem'] for d in self._data)
        for d in self._data:
            if d['Problem']:
                self.add_finding(d['Server'], details="%s (%s)" % (d['Problem'], d['Expiration']))
        return findings("Certificates of the servers", self._data, errors)


def _headers(url):
    """ List the missing security headers of a website. """
    url = url.strip() if "://" in url else "https://" + url.strip()
    if urlsplit(url).scheme.lower() not in ["http", "https"]:  # urllib also reads local files
        raise ValueError("bad URL, should start with http:// or https://")
    try:
        r = urlopen(Request(url, headers={'User-Agent': "Mozilla/5.0"}), timeout=TIMEOUT)
    except HTTPError as e:  # an error page also has headers
        r = e
    with r:
        headers, final = r.headers, r.geturl()
    policy, problems = (headers.get("Content-Security-Policy") or "").lower(), []
    if not final.lower().startswith("https://"):
        problems.append("not redirected to HTTPS")
    elif not headers.get("Strict-Transport-Security"):
        problems.append("no Strict-Transport-Security")
    if not policy:
        problems.append("no Content-Security-Policy")
    if not headers.get("X-Frame-Options") and "frame-ancestors" not in policy:
        problems.append("no protection against clickjacking (X-Frame-Options or frame-ancestors)")
    if (headers.get("X-Content-Type-Options") or "").strip().lower() != "nosniff":
        problems.append("no X-Content-Type-Options")
    if not headers.get("Referrer-Policy"):
        problems.append("no Referrer-Policy")
    disclosed = [headers[h] for h in ["Server", "X-Powered-By"] if any(c.isdigit() for c in headers.get(h) or "")]
    if disclosed:
        problems.append("discloses the version of its software (%s)" % ", ".join(disclosed))
    return OrderedDict([('Page', final), ('Problems', problems)])


class SecurityHeadersJob(JobBase):
    info = {
        'job_class_name': "Websites - Security headers check",
        'criticity':      "low",
        'notes':          "This will check the HTTP headers that protect the visitors of the websites of the provided "
                          "file. A notification is only sent when there is a problem.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of websites (host or URL)'}],
    }

    @report
    def run(self, websites_path, **kwargs):
        self._data, errors = check_each(_headers, read_entries(websites_path))
        self._notify = any(d['Problems'] for d in self._data.values())
        for website, d in self._data.items():
            if d['Problems']:
                self.add_finding(website, details=", ".join(d['Problems']))
        websites = OrderedDict((w, dict(d, Problems=d['Problems'] or "None")) for w, d in self._data.items())
        return findings("Security headers of the websites", websites, errors)
