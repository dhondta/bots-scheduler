"""Jobs to search for exposed services and leaks using LeakIX."""
from botscheduler import *
from pybots import LeakIXBot


API_KEY = {'type': 'string', 'description': 'LeakIX API key'}


def _table(events, *fields):
    """ Make the table of the distinct services or leaks. The summary and the credentials are left out on purpose, as
         they can hold leaked data while the reports are displayed to all the users. """
    rows = OrderedDict()
    for e in sorted(events, key=lambda e: e.get('time') or "", reverse=True):
        software, leak = (e.get('service') or {}).get('software') or {}, e.get('leak') or {}
        dataset = leak.get('dataset') or {}
        values = {
            'Host': e.get('host') or e.get('ip'), 'IP': e.get('ip'), 'Port': e.get('port'),
            'Protocol': e.get('protocol'),
            'Software': " ".join(software.get(k) or "" for k in ['name', 'version']).strip(),
            'Source': e.get('event_source'), 'Severity': leak.get('severity'),
            'Rows': dataset.get('rows'), 'Files': dataset.get('files'),
            'Last seen': (e.get('time') or "").split("T")[0],
        }
        row = OrderedDict((f, values[f]) for f in fields)
        rows.setdefault(tuple(v for f, v in row.items() if f != 'Last seen'), row)
    return list(rows.values())


def _format(found):
    d = OrderedDict()
    if found['leaks']:
        d['Leaks'] = _table(found['leaks'], 'Host', 'IP', 'Port', 'Source', 'Severity', 'Rows', 'Files', 'Last seen')
    if found['services']:
        d['Services'] = _table(found['services'], 'Host', 'IP', 'Port', 'Protocol', 'Software', 'Last seen')
    return d


class LeakIXHostsJob(JobBase):
    info = {
        'job_class_name': "LeakIX - Hosts, exposed services and leaks check",
        'notes':          "This will look hosts up on LeakIX. You must specify an API key (free) and a file with a "
                          "list of IP addresses or networks (in CIDR notation) to check for, up to 256 addresses.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of IP addresses or networks'}],
    }

    @report
    def run(self, api_key, ips_path, **kwargs):
        with LeakIXBot(api_key) as bot:
            self._data = bot.hosts_from_list(*read_entries(ips_path))
            errors = bot.errors
        return findings("Hosts found on LeakIX", {h: _format(d) for h, d in sort_hosts(self._data).items()}, errors)


class LeakIXDomainsJob(JobBase):
    info = {
        'job_class_name': "LeakIX - Domains, exposed services and leaks check",
        'notes':          "This will look domains up on LeakIX, with their subdomains. You must specify an API key "
                          "(free) and a file with a list of domain names to check for.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        with LeakIXBot(api_key) as bot:
            self._data = bot.domains_from_list(*read_entries(domains_path))
            errors = bot.errors
        return findings("Domains found on LeakIX", {h: _format(d) for h, d in sorted(self._data.items())}, errors)


class LeakIXSubdomainsJob(JobBase):
    info = {
        'job_class_name': "LeakIX - Subdomains enumeration",
        'notes':          "This will list the subdomains known by LeakIX. You must specify an API key (free) and a "
                          "file with a list of domain names.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        with LeakIXBot(api_key) as bot:
            self._data = bot._bulk(bot.subdomains, read_entries(domains_path))
            errors = bot.errors
        domains = OrderedDict()
        for domain, found in self._data.items():
            domains[domain] = [OrderedDict([
                ('Subdomain', s.get('subdomain')), ('Addresses', s.get('distinct_ips')),
                ('Last seen', (s.get('last_seen') or "").split("T")[0]),
            ]) for s in sorted(found, key=lambda s: s.get('subdomain') or "")]
        return findings("Subdomains found on LeakIX", domains, errors)
