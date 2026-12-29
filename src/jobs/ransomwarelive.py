"""Jobs to search for victims of ransomware groups using Ransomware.live."""
import re
from botscheduler import *
from core.base import CRITICITIES
from datetime import datetime, timedelta, timezone
from pybots import RansomwareLiveBot


COLUMNS = ["Victim", "Relevance", "Domain", "Group", "Sector", "Country", "Attack date", "Discovered", "Details"]
NAMES = {'type': 'file', 'description': 'Path to the list of names or domains of organizations'}


def _relevance(victim):
    """ Compare a victim with the profile of the organization, giving a description and a criticity (None: default). """
    domain = re.sub(r"^(https?://)?([^/:]*).*$", r"\2", victim['Domain'].strip())
    if organization.owns(domain) or organization.is_named(victim['Victim']):
        return "Your organization", "critical"
    if victim['Sector'] in organization.activities:
        return ("Same sector and country", "medium") if organization.in_country(victim['Country']) else \
               ("Same sector", "low")
    return "", None


def _victims(job, victims, name=""):
    """ Make the rows of the victims and add them to the findings of a job. """
    # the victims of a country have other field names than those of a search
    field = lambda v, *names: next((v[n] for n in names if v.get(n)), "")
    default, rows = job.meta_info()['criticity'], []
    for v in victims:
        row = OrderedDict([
            ('Victim', field(v, 'victim', 'post_title')), ('Domain', field(v, 'domain', 'website')),
            ('Group', field(v, 'group', 'group_name')), ('Sector', field(v, 'activity').replace("Not Found", "")),
            ('Country', field(v, 'country')), ('Attack date', field(v, 'attackdate', 'published')[:10]),
            ('Discovered', field(v, 'discovered')[:10]),
        ])
        relevance, criticity = _relevance(row)
        if relevance:
            row['Relevance'] = relevance
        details = ", ".join("%s: %s" % (k, row[k]) for k in row if k != "Victim" and row[k])
        row['Details'] = field(v, 'url') or (v.get('description') or "")[:300]
        # the profile never lowers the criticity, e.g. for a supplier in the same sector
        job.add_finding(" - ".join(x for x in [name, row['Victim'] or row['Domain'] or "Unnamed victim"] if x),
                        max(default, criticity or default, key=list(CRITICITIES).index), details)
        rows.append(row)
    if any('Relevance' in r for r in rows):  # same columns for all the rows
        rows = [OrderedDict((k, r.get(k, "")) for k in COLUMNS) for r in rows]
    return rows


def _by_name(job, found):
    return OrderedDict((name, _victims(job, victims, name)) for name, victims in sorted(found.items()))


def _last_victims(victims, days):
    """ Get the victims discovered during the last days, the last one first, with a warning if some may be missing. """
    # the dates of the service are in UTC, separated from the time by either a space or a "T"
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    discovered = lambda v: (v.get('discovered') or "").replace("T", " ")
    last, errors = [v for v in victims if discovered(v) >= start], {}
    if 0 < len(victims) == len(last):  # the service only gives the last ones
        errors['Older victims'] = "only the last %d victims are available" % len(victims)
    return sorted(last, key=discovered, reverse=True), errors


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
        return findings("Recent victims found on Ransomware.live", _by_name(self, self._data))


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
        return findings("Victims found on Ransomware.live", _by_name(self, self._data), errors)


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
        with RansomwareLiveBot() as bot:
            self._data, errors = _last_victims(bot.country(country.strip()), days)
        return findings("New victims on Ransomware.live", _victims(self, self._data), errors)


class RansomwareSectorJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - New victims of your sector",
        'criticity':      "low",
        'notes':          "This will list the organizations with the same sector of activity as yours, whatever their "
                          "country, among the last 100 victims claimed by ransomware groups. The sectors must be set "
                          "in the Settings page. The number of days should cover the time between two executions, "
                          "e.g. 1 for a daily job. The service is for personal use only.",
        'arguments':      [{'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 7}],
    }

    @report
    def run(self, days, **kwargs):
        if not organization.sectors:
            raise ValueError("The sectors of your organization are not set in the Settings page")
        if not organization.activities:
            raise ValueError("Ransomware.live has no equivalent for the sectors of your organization")
        with RansomwareLiveBot() as bot:
            victims, errors = _last_victims(bot.recent(), days)
        self._data = [v for v in victims if v.get('activity') in organization.activities]
        return findings(escape("New victims in the sector: " + ", ".join(organization.activities)),
                        _victims(self, self._data), errors)
