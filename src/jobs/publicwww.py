"""A job to search the source code of the websites using PublicWWW."""
from botscheduler import *
from pybots import PublicWWWAPI
from pybots.bots.security._common import BulkMixin


MAX_RESULTS = 100


class _Bot(BulkMixin, PublicWWWAPI):
    pass


class PublicWWWJob(JobBase):
    info = {
        'job_class_name': "PublicWWW - Websites with a given source code",
        'criticity':      "low",
        'notes':          "This will search for the websites whose source code matches the queries of the provided "
                          "file, one per line, e.g. for finding copies of your website from its analytics "
                          "identifier. You must specify the API token of a paid plan. Each query consumes your quota.",
        'arguments':      [{'type': 'string', 'description': 'PublicWWW API token'},
                           {'type': 'file', 'description': 'Path to the list of queries'}],
    }

    @report
    def run(self, token, queries_path, **kwargs):
        with _Bot(token) as bot:
            found = bot._bulk(lambda q: bot.search(q, per_page=MAX_RESULTS), read_entries(queries_path))
            errors = dict(bot.errors)
        self._data = OrderedDict()
        for query, r in found.items():
            results = r.get('results') or []
            if len(results) > 0:
                self._data[query] = [OrderedDict([
                    ('Website', w.get('url') or w.get('domain')), ('Rank', w.get('rank')),
                ]) for w in results]
            if (r.get('total') or 0) > len(results):
                errors[query] = "only the first %d websites of %d are listed" % (len(results), r['total'])
            elif r.get('truncated') or r.get('index_complete') is False:
                errors[query] = "some websites are missing"
        return findings("Websites found on PublicWWW", self._data, errors)
