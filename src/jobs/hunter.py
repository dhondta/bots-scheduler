"""A job to list the public email addresses of domains using Hunter."""
from botscheduler import *
from pybots import HunterBot


class HunterEmailsJob(JobBase):
    info = {
        'job_class_name': "Hunter - Public email addresses of domains",
        'criticity':      "info",
        'notes':          "This will list the professional email addresses found on public web pages for the domains "
                          "of the provided file, i.e. those exposed to phishing. You must specify an API key (free) "
                          "and the maximum number of addresses per domain. The free accounts can only get 10 of them.",
        'arguments':      [{'type': 'string', 'description': 'Hunter API key'},
                           {'type': 'file', 'description': 'Path to the list of domain names'},
                           {'type': 'range', 'description': 'Maximum number of addresses per domain', 'min': 10,
                            'max': 500, 'step': 10}],
    }

    @report
    def run(self, api_key, domains_path, limit, **kwargs):
        with HunterBot(api_key) as bot:
            self._data = bot.emails_from_list(*read_entries(domains_path), limit=limit)
            errors = dict(bot.errors)
        domains = OrderedDict()
        for domain, emails in sorted(self._data.items()):
            if len(emails) >= limit:
                errors[domain] = "only the first %d addresses are listed" % limit
            domains[domain] = [OrderedDict([
                ('Email', e['Email']), ('Name', e['Name']), ('Position', e['Position']), ('Type', e['Type']),
                ('Confidence', "" if e['Confidence'] is None else "%d%%" % e['Confidence']),
                ('Sources', ", ".join(e['Sources'][:3])),
            ]) for e in emails]
        return findings("Email addresses found by Hunter", domains, errors)
