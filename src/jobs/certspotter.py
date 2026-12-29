"""Jobs to search the Certificate Transparency logs using Cert Spotter."""
from botscheduler import *
from pybots import CertSpotterBot


DOMAINS = {'type': 'file', 'description': 'Path to the list of domain names'}
API_KEY = {'type': 'string', 'description': 'Cert Spotter API key', 'optional': True}


class CertSpotterCertificatesJob(JobBase):
    info = {
        'job_class_name': "Cert Spotter - New certificates check",
        'criticity':      "low",
        'notes':          "This will list the certificates recently issued for the domains of the provided file and "
                          "for their subdomains. The number of days should cover the time between two executions, "
                          "e.g. 1 for a daily job. The API key is optional but allows more requests.",
        'arguments':      [DOMAINS, {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90},
                           API_KEY],
    }

    @report
    def run(self, domains_path, days, api_key="", **kwargs):
        with CertSpotterBot(api_key or None) as bot:
            self._data = bot.certificates_from_list(*read_entries(domains_path), days=days)
            errors = bot.errors
        domains = OrderedDict()
        for domain, certificates in sorted(self._data.items()):
            domains[domain] = [OrderedDict([
                ('Names', ", ".join(c['names'])), ('Issuer', c['issuer']), ('Not before', c['not_before']),
                ('Not after', c['not_after']), ('Revoked', {True: "Yes", False: "No"}.get(c['revoked'], "Unknown")),
            ]) for c in sorted(certificates, key=lambda c: c['not_before'], reverse=True)]
        return findings("New certificates found by Cert Spotter", domains, errors)


class CertSpotterHostsJob(JobBase):
    info = {
        'job_class_name': "Cert Spotter - Hosts enumeration from certificates",
        'criticity':      "info",
        'notes':          "This will list the hostnames contained in the unexpired certificates of the domains of the"
                          " provided file. The API key is optional but allows more requests.",
        'arguments':      [DOMAINS, API_KEY],
    }

    @report
    def run(self, domains_path, api_key="", **kwargs):
        with CertSpotterBot(api_key or None) as bot:
            self._data = bot.names_from_list(*read_entries(domains_path))
            errors = bot.errors
        domains = OrderedDict(sorted(self._data.items()))
        return findings("Hosts found from certificates via Cert Spotter", domains, errors)
