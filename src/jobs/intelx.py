"""Jobs to search the leaks, the pastes and the darknet using Intelligence X."""
from botscheduler import *
from datetime import datetime, timedelta, timezone
from pybots import IntelXBot


API_KEY = {'type': 'string', 'description': 'Intelligence X API key'}
MAX_RESULTS = 100


def _partial(found, errors):
    """ Add a message for the entries that may have more results than those collected. """
    return dict(errors, **{entry: "only the first %d results are listed" % MAX_RESULTS
                           for entry, results in found.items() if len(results) >= MAX_RESULTS})


class IntelXDocumentsJob(JobBase):
    info = {
        'job_class_name': "Intelligence X - New leaks and pastes check",
        'criticity':      "medium",
        'notes':          "This will search the leaks, the pastes and the darknet for the documents of the last days "
                          "that mention the terms of the provided file, i.e. email addresses, domains, URLs or IP "
                          "addresses. You must specify an API key. The number of days should cover the time between "
                          "two executions, e.g. 1 for a daily job.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of terms'},
                           {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90}],
    }

    @report
    def run(self, api_key, terms_path, days, **kwargs):
        now, fmt = datetime.now(timezone.utc), "%Y-%m-%d %H:%M:%S"
        dates = {'date_from': (now - timedelta(days=days)).strftime(fmt), 'date_to': now.strftime(fmt)}
        with IntelXBot(api_key) as bot:
            self._data = bot._bulk(lambda t: bot.search(t, MAX_RESULTS, **dates), read_entries(terms_path))
            errors = _partial(self._data, bot.errors)
        terms = OrderedDict()
        for term, documents in self._data.items():
            # only the names are given, as the reports are displayed to all the users
            terms[term] = [OrderedDict([
                ('Name', d.get('name') or "Untitled"), ('Date', (d.get('date') or "").split("T")[0]),
                ('Category', d.get('bucket') or ""), ('Link', "https://intelx.io/?did=" + d['systemid']),
            ]) for d in documents]
        return findings("New documents found on Intelligence X", terms, errors)


class IntelXPhonebookJob(JobBase):
    info = {
        'job_class_name': "Intelligence X - Email addresses and hosts of domains",
        'criticity':      "info",
        'notes':          "This will list the email addresses and the hosts of the domains of the provided file that "
                          "Intelligence X found in its archives. You must specify an API key whose license includes "
                          "the phonebook.",
        'arguments':      [API_KEY, {'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, api_key, domains_path, **kwargs):
        domains, errors = OrderedDict(), {}
        entries = read_entries(domains_path)
        with IntelXBot(api_key) as bot:
            for title, target in [("Email addresses", "emails"), ("Hosts", "domains")]:
                found = bot._bulk(lambda d: bot.phonebook(d, target, MAX_RESULTS), entries)
                for domain, message in _partial(found, bot.errors).items():
                    errors["%s (%s)" % (domain, title.lower())] = message
                for domain, results in found.items():
                    values = sorted({r['selectorvalue'] for r in results if r.get('selectorvalue')})
                    domains.setdefault(domain, OrderedDict())[title] = values
        self._data = domains
        return findings("Email addresses and hosts found on Intelligence X", domains, errors)
