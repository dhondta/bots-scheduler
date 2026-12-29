"""A job to check whether addresses scan the Internet using GreyNoise."""
from botscheduler import *
from pybots import GreyNoiseBot


class GreyNoiseJob(JobBase):
    info = {
        'job_class_name': "GreyNoise - Hosts scanning the Internet check",
        'criticity':      "high",
        'notes':          "This will check whether your IP addresses were seen scanning the Internet, which is a sign"
                          " of compromise. You must specify a file with a list of IP addresses or networks (in CIDR "
                          "notation), up to 256 addresses. The free searches are limited to about 50 addresses per "
                          "week.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of IP addresses or networks'},
                           {'type': 'string', 'description': 'GreyNoise API key', 'optional': True}],
    }

    @report
    def run(self, ips_path, api_key="", **kwargs):
        with GreyNoiseBot(api_key or None) as bot:
            self._data = bot.scanners_from_list(*read_entries(ips_path))
            errors = bot.errors
        hosts = OrderedDict()
        for ip, d in sort_hosts(self._data).items():
            hosts[ip] = OrderedDict((k.replace("_", " ").capitalize(), d.get(k)) for k in
                                    ['classification', 'name', 'last_seen', 'link'])
        return findings("Hosts seen scanning the Internet by GreyNoise", hosts, errors)
