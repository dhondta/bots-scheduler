"""A job to run a ZoomEye search."""
from botscheduler import *
from pybots import ZoomEyeBot


class ZoomEyeHostsCheckJob(JobBase):
    info = {
        'job_class_name': "ZoomEye - Hosts and open ports check",
        'criticity':      "low",
        'notes':          "This will perform a search on ZoomEye. You must specify an API key and a file with a list "
                          "of IP addresses or networks (in CIDR notation) to check for, up to 256 addresses. The "
                          "results consume points.",
        'arguments':      [{'type': 'string', 'description': 'ZoomEye API key'},
                           {'type': 'file', 'description': 'Path to the list of IP addresses or networks'}],
    }

    @report
    def run(self, api_key, ips_path, **kwargs):
        with ZoomEyeBot(api_key) as bot:
            self._data = bot.hosts_from_list(*read_entries(ips_path))
            errors = bot.errors
        return findings("Hosts found on ZoomEye", sort_hosts(self._data), errors)
