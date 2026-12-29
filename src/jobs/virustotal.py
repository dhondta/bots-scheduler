"""Jobs to check hosts and files using VirusTotal."""
from botscheduler import *
from ipaddress import ip_address
from pybots import VirusTotalAPI
from pybots.bots.security._common import BulkMixin


API_KEY = {'type': 'string', 'description': 'VirusTotal API key'}


class _Bot(BulkMixin, VirusTotalAPI):
    pass


class VirusTotalHostsJob(JobBase):
    info = {
        'job_class_name': "VirusTotal - Malicious URLs of hosts check",
        'criticity':      "high",
        'notes':          "This will list the URLs of IP addresses and domains that are detected as malicious on "
                          "VirusTotal. You must specify an API key (free) and a file with a list of IPv4 addresses and "
                          "domain names. The free API is limited to 4 requests per minute, for non-commercial use.",
        'arguments':      [API_KEY,
                           {'type': 'file', 'description': 'Path to the list of IP addresses and domain names'}],
    }

    @report
    def run(self, api_key, hosts_path, **kwargs):
        def _check(host):
            try:
                ip_address(host)
                r = bot.ip.report(host)
            except ValueError:
                r = bot.domain.report(host)
            return [OrderedDict([
                ('URL', u.get('url')), ('Detections', "%s/%s" % (u.get('positives'), u.get('total'))),
                ('Date', u.get('scan_date')),
            ]) for u in r.get('detected_urls') or []]
        with _Bot(api_key) as bot:
            self._data = bot._bulk(_check, read_entries(hosts_path))
            errors = bot.errors
        return findings("Hosts with malicious URLs according to VirusTotal", sort_hosts(self._data), errors)


class VirusTotalFilesJob(JobBase):
    info = {
        'job_class_name': "VirusTotal - Malicious files check",
        'criticity':      "high",
        'notes':          "This will search VirusTotal for the hashes of files. You must specify an API key (free) "
                          "and a file with a list of MD5, SHA-1 or SHA-256 hashes. No file is sent. The free API is "
                          "limited to 4 requests per minute, for non-commercial use.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of hashes'}],
    }

    @report
    def run(self, api_key, hashes_path, **kwargs):
        def _check(value):
            r = bot.file.report(value)
            if r.get('positives'):  # missing if the file is unknown
                names = {s['result'] for s in (r.get('scans') or {}).values() if s.get('result')}
                return OrderedDict([
                    ('Detections', "%s/%s" % (r['positives'], r.get('total'))), ('Date', r.get('scan_date')),
                    ('Names', ", ".join(sorted(names))), ('Details', r.get('permalink')),
                ])
        with _Bot(api_key) as bot:
            self._data = bot._bulk(_check, read_entries(hashes_path))
            errors = bot.errors
        return findings("Malicious files according to VirusTotal", self._data, errors)
