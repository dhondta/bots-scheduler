"""A job to check hosts using Netlas."""
from botscheduler import *
from pybots import NetlasBot


class NetlasHostsCheckJob(JobBase):
    info = {
        'job_class_name': "Netlas - Hosts and open ports check",
        'criticity':      "low",
        'notes':          "This will look hosts up on Netlas. You must specify a file with a list of IP addresses and "
                          "domain names to check for. The API key is optional but allows more requests. The free "
                          "accounts are limited to 50 requests per day, for non-commercial use.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of IP addresses and domain names'},
                           {'type': 'string', 'description': 'Netlas API key', 'optional': True}],
    }

    @report
    def run(self, hosts_path, api_key="", **kwargs):
        with NetlasBot(api_key or None) as bot:
            self._data = bot.hosts_from_list(*read_entries(hosts_path))
            errors = bot.errors
        return findings("Hosts found on Netlas", sort_hosts(self._data), errors)
