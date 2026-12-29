"""Jobs to run checks using the Censys Platform."""
from botscheduler import *
from pybots import CensysBot


TOKEN = {'type': 'string', 'description': 'Censys personal access token'}
ORGANIZATION = {'type': 'string', 'description': 'Censys organization ID, for a paid account', 'optional': True}


class CensysHostsCheckJob(JobBase):
    info = {
        'job_class_name': "Censys - Hosts and open ports check",
        'criticity':      "low",
        'notes':          "This will look hosts up on Censys. You must specify a personal access token and a file "
                          "with a list of IP addresses or networks (in CIDR notation) to check for, up to 256 "
                          "addresses. Each address consumes credits.",
        'arguments':      [TOKEN, {'type': 'file', 'description': 'Path to the list of IP addresses or networks'},
                           ORGANIZATION],
    }

    @report
    def run(self, token, ips_path, organization_id="", **kwargs):
        with CensysBot(token, organization_id or None) as bot:
            self._data = bot.hosts_from_ips(*read_entries(ips_path))
        return findings("Hosts found on Censys", sort_hosts(self._data))


class CensysHostsEnumeration(JobBase):
    info = {
        'job_class_name': "Censys - Hosts enumeration from available certificates",
        'criticity':      "info",
        'notes':          "This will perform a search on Censys for hostnames contained in public certificates. You "
                          "must specify a personal access token and a file with a list of domain names. The search is"
                          " not available with a free account ; Cert Spotter provides a similar job for free.",
        'arguments':      [TOKEN, {'type': 'file', 'description': 'Path to the list of domain names'}, ORGANIZATION],
    }

    @report
    def run(self, token, domains_path, organization_id="", **kwargs):
        with CensysBot(token, organization_id or None) as bot:
            self._data = bot.hosts_from_certificates(*read_entries(domains_path))
        return findings("Hosts found from certificates via Censys", OrderedDict(sorted(self._data.items())))
