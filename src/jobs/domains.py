"""Jobs to check domains."""
import json
from botscheduler import *
from datetime import datetime, timezone
from dns.exception import DNSException
from dns.resolver import NXDOMAIN, NoAnswer, resolve
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen


DOMAINS = {'type': 'file', 'description': 'Path to the list of domain names'}
RDAP = "https://rdap.org/domain/"  # redirects to the service of the registry


def _expiration(domain):
    """ Get the expiration date of a domain with RDAP, which replaces Whois. """
    name = domain.strip().lower().encode("idna").decode()
    try:
        with urlopen(Request(RDAP + quote(name, safe=""), headers={'User-Agent': "Mozilla/5.0"}), timeout=30) as r:
            events = json.load(r).get('events') or []
    except HTTPError as e:
        if e.code == 404:
            raise ValueError("not registered, or its registry does not provide this information")
        raise
    date = next((e.get('eventDate') for e in events if e.get('eventAction') == "expiration"), None)
    if date is None:
        raise ValueError("its registry does not provide the expiration date")
    return datetime.strptime(date[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)


class DomainExpirationJob(JobBase):
    info = {
        'job_class_name': "Domains - Expiration check",
        'criticity':      "high",
        'notes':          "This will check when the domains of the provided file expire. A notification is only sent "
                          "when a domain expires within the given number of days. Some registries do not provide the "
                          "date, e.g. those of .be and .eu.",
        'arguments':      [DOMAINS, {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90}],
    }

    @report
    def run(self, domains_path, days, **kwargs):
        dates, errors = check_each(_expiration, read_entries(domains_path), workers=2)
        now, self._data = datetime.now(timezone.utc), []
        for domain, date in sorted(dates.items(), key=lambda x: x[1]):
            left = (date - now).days
            self._data.append(OrderedDict([
                ('Domain', domain), ('Expiration', date.strftime("%Y-%m-%d")), ('Days left', left),
                ('Problem', "Expired" if left < 0 else "Expires soon" if left <= days else ""),
            ]))
        self._notify = any(d['Problem'] for d in self._data)
        for d in self._data:
            if d['Problem']:
                self.add_finding(d['Domain'], details="%s (%s)" % (d['Problem'], d['Expiration']))
        return findings("Expiration of the domains", self._data, errors)


def _records(name, rtype, required=False):
    try:
        return [r for r in resolve(name, rtype, lifetime=10)]
    except NXDOMAIN:
        if required:
            raise ValueError("this domain does not exist")
        return []
    except NoAnswer:
        return []
    except DNSException as e:
        raise OSError(str(e))


def _texts(name, prefix):
    texts = [b"".join(r.strings).decode(errors="replace").strip() for r in _records(name, "TXT")]
    return [t for t in texts if t.lower().split(";")[0].split(" ")[0].strip() == prefix]


def _email_protection(domain):
    mx = [r.exchange.to_text(True) for r in sorted(_records(domain, "MX", True), key=lambda r: r.preference)]
    spf, dmarc, problems = _texts(domain, "v=spf1"), _texts("_dmarc." + domain, "v=dmarc1"), []
    if len(spf) == 0:
        problems.append("no SPF record")
    elif len(spf) > 1:
        problems.append("multiple SPF records, hence these are ignored")
    else:
        terms = spf[0].lower().split()
        if "all" in terms or "+all" in terms:
            problems.append("SPF allows any server")
        elif not any(t in ["-all", "~all"] or t.startswith("redirect=") for t in terms):
            problems.append("SPF does not reject the other servers")
    if len(dmarc) != 1:
        problems.append("multiple DMARC records, hence these are ignored" if dmarc else "no DMARC record")
    else:
        tags = dict(tuple(x.strip().lower() for x in t.split("=", 1)) for t in dmarc[0].split(";") if "=" in t)
        if tags.get('p') not in ["quarantine", "reject"]:
            problems.append("DMARC does not block the spoofed emails")
    return OrderedDict([('Mail servers', ", ".join(m for m in mx if m != ".")), ('SPF', ", ".join(spf)),
                        ('DMARC', ", ".join(dmarc)), ('Problems', ", ".join(problems))])


class EmailProtectionJob(JobBase):
    info = {
        'job_class_name': "Domains - Email spoofing protection check",
        'criticity':      "medium",
        'notes':          "This will check the SPF and DMARC records of the domains of the provided file, which "
                          "prevent others from sending emails on their behalf. Domains that do not send emails need "
                          "them too. A notification is only sent when there is a problem.",
        'arguments':      [DOMAINS],
    }

    @report
    def run(self, domains_path, **kwargs):
        self._data, errors = check_each(_email_protection, read_entries(domains_path))
        self._notify = any(d['Problems'] for d in self._data.values())
        for domain, d in self._data.items():
            if d['Problems']:
                self.add_finding(domain, details=d['Problems'])
        return findings("Protection of the domains against email spoofing", self._data, errors)
