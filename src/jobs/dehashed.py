"""A job to search for leaked accounts using DeHashed."""
from botscheduler import *
from pybots import DeHashedAPI
from pybots.bots.security._common import BulkMixin


MAX_ENTRIES = 1000


class _Bot(BulkMixin, DeHashedAPI):
    pass


def _join(value):
    return ", ".join(map(str, value)) if isinstance(value, list) else value or ""


class DeHashedDomainsJob(JobBase):
    info = {
        'job_class_name': "DeHashed - Leaked accounts of domains check",
        'criticity':      "high",
        'notes':          "This will search DeHashed for the leaked accounts of the domains of the provided file. You"
                          " must specify an API key (paid). The passwords are not included in the report.",
        'arguments':      [{'type': 'string', 'description': 'DeHashed API key'},
                           {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        with _Bot(api_key=api_key) as bot:
            self._data = bot._bulk(lambda d: bot.search.domain(d, size=MAX_ENTRIES), read_entries(domains_path))
            errors = dict(bot.errors)
        domains = OrderedDict()
        for domain, entries in self._data.items():
            if len(entries) >= MAX_ENTRIES:
                errors[domain] = "only the first %d entries are listed" % MAX_ENTRIES
            # the reports are displayed to all the users, hence these only tell whether a password was leaked
            domains[domain] = [OrderedDict([
                ('Email', _join(e.get('email'))), ('Username', _join(e.get('username'))),
                ('Password', "Leaked" if e.get('password') else "Hash leaked" if e.get('hashed_password') else ""),
                ('Source', _join(e.get('database_name'))),
            ]) for e in entries]
        return findings("Leaked accounts found on DeHashed", domains, errors)
