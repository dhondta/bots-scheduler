"""Jobs to search for hosts and their past addresses using SecurityTrails."""
from botscheduler import *
from pybots import SecurityTrailsBot


API_KEY = {'type': 'string', 'description': 'SecurityTrails API key'}


class SecurityTrailsSubdomainsJob(JobBase):
    info = {
        'job_class_name': "SecurityTrails - Subdomains enumeration",
        'criticity':      "info",
        'notes':          "This will list the subdomains known by SecurityTrails. You must specify an API key and a "
                          "file with a list of domain names. Each domain consumes a request of your monthly quota.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        with SecurityTrailsBot(api_key) as bot:
            self._data = bot.names_from_list(*read_entries(domains_path))
            errors = bot.errors
        return findings("Subdomains found on SecurityTrails", OrderedDict(sorted(self._data.items())), errors)


class SecurityTrailsAddressesJob(JobBase):
    info = {
        'job_class_name': "SecurityTrails - Current and past addresses of hosts",
        'criticity':      "info",
        'notes':          "This will list the IPv4 addresses that hosts have, or had, according to SecurityTrails, "
                          "e.g. for finding a server that is still reachable besides its protection. You must specify "
                          "an API key and a file with a list of host names. Each host consumes at least one request of "
                          "your monthly quota.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of host names'}],
    }

    @report
    def run(self, api_key, hosts_path, **kwargs):
        with SecurityTrailsBot(api_key) as bot:
            self._data = bot.addresses_from_list(*read_entries(hosts_path))
            errors = bot.errors
        hosts = OrderedDict()
        for host, addresses in sorted(self._data.items()):
            hosts[host] = [OrderedDict([
                ('IP', a['IP']), ('First seen', a['First seen']), ('Last seen', a['Last seen']),
                ('Organizations', ", ".join(a['Organizations'])),
            ]) for a in sorted(addresses, key=lambda a: a['Last seen'], reverse=True)]
        return findings("Addresses found on SecurityTrails", hosts, errors)
