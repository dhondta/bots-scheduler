"""Jobs to search for victims of ransomware groups using Ransomware.live."""
from botscheduler import *
from datetime import datetime, timedelta, timezone
from pybots import RansomwareLiveBot


NAMES = {'type': 'file', 'description': 'Path to the list of names or domains of organizations'}


def _victims(victims):
    # the victims of a country have other field names than those of a search
    field = lambda v, *names: next((v[n] for n in names if v.get(n)), "")
    return [OrderedDict([
        ('Victim', field(v, 'victim', 'post_title')), ('Domain', field(v, 'domain', 'website')),
        ('Group', field(v, 'group', 'group_name')), ('Country', field(v, 'country')),
        ('Attack date', field(v, 'attackdate', 'published')[:10]), ('Discovered', field(v, 'discovered')[:10]),
        ('Details', field(v, 'url') or (v.get('description') or "")[:300]),
    ]) for v in victims]


def _by_name(found):
    return OrderedDict((name, _victims(victims)) for name, victims in sorted(found.items()))


class RansomwareRecentVictimsJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - Recent victims check",
        'criticity':      "high",
        'notes':          "This will search for the organizations of the provided file, e.g. your suppliers, among "
                          "the last 100 victims claimed by ransomware groups. This covers a few days only, hence it "
                          "should run at least once a day. The service is for personal use only.",
        'arguments':      [NAMES],
    }

    @report
    def run(self, names_path, **kwargs):
        with RansomwareLiveBot() as bot:
            self._data = bot.recent_victims(*read_entries(names_path))
        return findings("Recent victims found on Ransomware.live", _by_name(self._data))


class RansomwareVictimsJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - All victims search",
        'criticity':      "medium",
        'notes':          "This will search for the organizations of the provided file among all the victims claimed "
                          "by ransomware groups. It takes one minute per organization, because of the rate limit of "
                          "the service. The service is for personal use only.",
        'arguments':      [NAMES],
    }

    @report
    def run(self, names_path, **kwargs):
        with RansomwareLiveBot() as bot:
            self._data = bot.victims_from_list(*read_entries(names_path))
            errors = bot.errors
        return findings("Victims found on Ransomware.live", _by_name(self._data), errors)


class RansomwareCountryJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - New victims of a country",
        'criticity':      "info",
        'notes':          "This will list the victims of a country that were discovered during the last days. The "
                          "number of days should cover the time between two executions, e.g. 1 for a daily job. The "
                          "service is for personal use only.",
        'arguments':      [{'type': 'string', 'description': 'Country code, e.g. BE'},
                           {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 90}],
    }

    @report
    def run(self, country, days, **kwargs):
        # the dates of the service are in UTC, separated from the time by either a space or a "T"
        start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        discovered = lambda v: (v.get('discovered') or "").replace("T", " ")
        with RansomwareLiveBot() as bot:
            known = bot.country(country.strip())
        self._data, errors = [v for v in known if discovered(v) >= start], {}
        if 0 < len(known) == len(self._data):  # the service only gives the last ones
            errors['Older victims'] = "only the last %d victims are available" % len(known)
        victims = sorted(self._data, key=discovered, reverse=True)
        return findings("New victims on Ransomware.live", _victims(victims), errors)
