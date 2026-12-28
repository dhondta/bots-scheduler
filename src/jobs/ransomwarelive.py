"""Jobs to search for victims of ransomware groups using Ransomware.live."""
from botscheduler import *
from pybots import RansomwareLiveBot


NAMES = {'type': 'file', 'description': 'Path to the list of names or domains of organizations'}


def _victims(found):
    organizations = OrderedDict()
    for name, victims in sorted(found.items()):
        organizations[name] = [OrderedDict([
            ('Victim', v.get('victim')), ('Domain', v.get('domain')), ('Group', v.get('group')),
            ('Country', v.get('country')), ('Attack date', (v.get('attackdate') or "").split("T")[0].split(" ")[0]),
            ('Discovered', (v.get('discovered') or "").split("T")[0].split(" ")[0]), ('Details', v.get('url')),
        ]) for v in victims]
    return organizations


class RansomwareRecentVictimsJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - Recent victims check",
        'notes':          "This will search for the organizations of the provided file, e.g. your suppliers, among "
                          "the last 100 victims claimed by ransomware groups. This covers a few days only, hence it "
                          "should run at least once a day. The service is for personal use only.",
        'arguments':      [NAMES],
    }

    @report
    def run(self, names_path, **kwargs):
        with RansomwareLiveBot() as bot:
            self._data = bot.recent_victims(*read_entries(names_path))
        return findings("Recent victims found on Ransomware.live", _victims(self._data))


class RansomwareVictimsJob(JobBase):
    info = {
        'job_class_name': "Ransomware.live - All victims search",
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
        return findings("Victims found on Ransomware.live", _victims(self._data), errors)
