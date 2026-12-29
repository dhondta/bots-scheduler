"""A job to run a Shodan search."""
from botscheduler import *
from pybots import ShodanBot
from pybots.bots.security._common import BulkMixin


class _Bot(BulkMixin, ShodanBot):
    pass


class ShodanHostsCheckJob(JobBase):
    info = {
        'job_class_name': "Shodan - Hosts and open services check",
        'criticity':      "low",
        'notes':          "This will perform a search on Shodan. You must specify an API key and a file with a list of "
                          "IP addresses or networks (in CIDR notation) to check for.",
        'arguments':      [{'type': 'string', 'description': 'Shodan API key'},
                           {'type': 'file', 'description': 'Path to the list of IP addresses or networks'}],
    }

    @report
    def run(self, api_key, ips_path, **kwargs):
        with ShodanBot(api_key) as bot:
            self._data = bot.hosts_from_list(*read_entries(ips_path))
        return [Section("Hosts found on Shodan"), Data(sort_hosts(self._data))]


class ShodanSubdomainsJob(JobBase):
    info = {
        'job_class_name': "Shodan - Subdomains enumeration",
        'criticity':      "info",
        'notes':          "This will list the DNS records of domains and their subdomains known by Shodan. You must "
                          "specify the API key of a paid plan and a file with a list of domain names. Each domain "
                          "consumes a query credit.",
        'arguments':      [{'type': 'string', 'description': 'Shodan API key'},
                           {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        with _Bot(api_key) as bot:
            bot.info()  # determines the plan of the API key
            self._data = bot._bulk(lambda d: bot.dns.domain(d).get('data'), read_entries(domains_path))
            errors = bot.errors
        domains = OrderedDict()
        for domain, records in self._data.items():
            domains[domain] = [OrderedDict([
                ('Host', ".".join(x for x in [r.get('subdomain'), domain] if x)), ('Type', r.get('type')),
                ('Value', r.get('value')), ('Last seen', (r.get('last_seen') or "").split("T")[0]),
            ]) for r in records]
        return findings("Subdomains found on Shodan", domains, errors)
