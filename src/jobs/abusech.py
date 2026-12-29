"""A job to check whether hosts are linked to malware using abuse.ch."""
from botscheduler import *
from pybots import AbuseCHBot


class AbuseCHJob(JobBase):
    info = {
        'job_class_name': "abuse.ch - Hosts linked to malware check",
        'criticity':      "critical",
        'notes':          "This will search URLhaus and ThreatFox for malicious URLs and indicators of compromise. "
                          "You must specify an Auth-Key (free) and a file with a list of IP addresses, hostnames and "
                          "domains to check for.",
        'arguments':      [{'type': 'string', 'description': 'abuse.ch Auth-Key'},
                           {'type': 'file', 'description': 'Path to the list of IP addresses, hostnames and domains'}],
    }

    @report
    def run(self, auth_key, hosts_path, **kwargs):
        with AbuseCHBot(auth_key) as bot:
            self._data = bot.hosts_from_list(*read_entries(hosts_path))
            errors = bot.errors
        hosts = OrderedDict()
        for host, found in sort_hosts(self._data).items():
            hosts[host] = d = OrderedDict()
            if found['urls']:
                d['Malicious URLs (URLhaus)'] = [OrderedDict([
                    ('URL', u.get('url')), ('Status', u.get('url_status')), ('Threat', u.get('threat')),
                    ('Tags', ", ".join(u.get('tags') or [])), ('Date added', u.get('date_added')),
                ]) for u in found['urls']]
            if found['iocs']:
                d['Indicators of compromise (ThreatFox)'] = [OrderedDict([
                    ('Indicator', i.get('ioc')), ('Threat', i.get('threat_type')),
                    ('Malware', i.get('malware_printable')),
                    ('Confidence (%)', i.get('confidence_level')), ('First seen', i.get('first_seen')),
                ]) for i in found['iocs']]
        return findings("Hosts linked to malware according to abuse.ch", hosts, errors)


class AbuseCHFilesJob(JobBase):
    info = {
        'job_class_name': "abuse.ch - Malicious files check",
        'criticity':      "high",
        'notes':          "This will search URLhaus and ThreatFox for the hashes of files. You must specify an Auth-"
                          "Key (free) and a file with a list of MD5 or SHA-256 hashes to check for.",
        'arguments':      [{'type': 'string', 'description': 'abuse.ch Auth-Key'},
                           {'type': 'file', 'description': 'Path to the list of MD5 or SHA-256 hashes'}],
    }

    @report
    def run(self, auth_key, hashes_path, **kwargs):
        def _check(value):
            payload, iocs = bot.urlhaus.lookup.payload(value), bot.threatfox.hash(value)
            if payload or iocs:
                names = [payload.get('signature')] + [i.get('malware_printable') for i in iocs]
                return OrderedDict([
                    ('Malware', ", ".join(sorted({n for n in names if n})) or "Unknown"),
                    ('Type', payload.get('file_type')), ('First seen', payload.get('firstseen')),
                    ('Indicators', ", ".join(i['ioc'] for i in iocs if i.get('ioc'))),
                ])
        with AbuseCHBot(auth_key) as bot:
            self._data = bot._bulk(_check, read_entries(hashes_path))
            errors = bot.errors
        return findings("Malicious files according to abuse.ch", self._data, errors)
