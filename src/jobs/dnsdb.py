"""Jobs to search the history of the DNS records using DNSDB."""
from botscheduler import *
from datetime import datetime, timezone
from pybots import DNSDBBot


API_KEY = {'type': 'string', 'description': 'DNSDB API key'}
DAYS = {'type': 'range', 'description': 'Seen within this number of days', 'min': 1, 'max': 365}
MAX_RECORDS = 1000


def _date(record, name):
    # the records come either from the sensors or from the zone files, with different field names
    timestamp = record.get("time_" + name) or record.get("zone_time_" + name)
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%d") if timestamp else ""


def _table(records):
    """ Make the table of the distinct host names, with their record types and the dates of all their records. """
    names = OrderedDict()
    for r in records:
        names.setdefault(r['rrname'].rstrip(".").replace("_WILDCARD_", "*"), []).append(r)
    return [OrderedDict([
        ('Host', name), ('Types', ", ".join(sorted({r['rrtype'] for r in found if r.get('rrtype')}))),
        ('First seen', min((d for d in (_date(r, "first") for r in found) if d), default="")),
        ('Last seen', max(_date(r, "last") for r in found)),
    ]) for name, found in sorted(names.items())]


class _DNSDBJob(JobBase):
    """ Common part of the jobs, only differing by the lookup. """
    def _run(self, title, api_key, path, lookup):
        with DNSDBBot(api_key) as bot:
            self._data = bot._bulk(lambda entry: lookup(bot, entry), read_entries(path))
            errors = dict(bot.errors)
        for entry, records in self._data.items():
            if len(records) >= MAX_RECORDS:
                errors[entry] = "only the first %d records were read" % MAX_RECORDS
        return findings(title, OrderedDict((e, _table(r)) for e, r in self._data.items()), errors)


class DNSDBSubdomainsJob(_DNSDBJob):
    info = {
        'job_class_name': "DNSDB - Subdomains enumeration",
        'criticity':      "info",
        'notes':          "This will list the names of the domains of the provided file that were seen in the DNS "
                          "during the last days. You must specify an API key. Each domain consumes a query.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of domain names'}, DAYS],
    }

    @report
    def run(self, api_key, domains_path, days, **kwargs):
        return self._run("Hosts found on DNSDB", api_key, domains_path,
                         lambda bot, domain: bot.rrset("*." + domain, days=days, limit=MAX_RECORDS))


class DNSDBAddressesJob(_DNSDBJob):
    info = {
        'job_class_name': "DNSDB - Names pointing to addresses",
        'criticity':      "info",
        'notes':          "This will list the names that pointed to your IP addresses during the last days, e.g. for "
                          "finding forgotten or unexpected ones. You must specify an API key and a file with a list "
                          "of IP addresses or networks (in CIDR notation) of any size. Each one consumes a query.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of IP addresses or networks'},
                           DAYS],
    }

    @report
    def run(self, api_key, ips_path, days, **kwargs):
        return self._run("Names found on DNSDB", api_key, ips_path,
                         lambda bot, ip: bot.rdata.ip(ip, days=days, limit=MAX_RECORDS))
