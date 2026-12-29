"""A job to search for Wi-Fi networks using WiGLE."""
from botscheduler import *
from datetime import datetime, timedelta, timezone
from pybots import WiGLEAPI
from pybots.bots.security._common import BulkMixin


class _Bot(BulkMixin, WiGLEAPI):
    pass


class WiGLENetworksJob(JobBase):
    info = {
        'job_class_name': "WiGLE - Wi-Fi networks with given names",
        'criticity':      "low",
        'notes':          "This will list the access points that use the network names (SSID) of the provided file "
                          "and that were seen by WiGLE users during the last days, e.g. for finding one that imitates "
                          "your network or that is badly protected. You must specify the API name and token of your "
                          "account (free, for non-commercial use). The country code, e.g. BE, is optional.",
        'arguments':      [{'type': 'string', 'description': 'WiGLE API name'},
                           {'type': 'string', 'description': 'WiGLE API token'},
                           {'type': 'file', 'description': 'Path to the list of network names (SSID)'},
                           {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 365},
                           {'type': 'string', 'description': 'Country code', 'optional': True}],
    }

    @report
    def run(self, api_name, api_token, ssids_path, days, country="", **kwargs):
        start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y%m%d%H%M%S")
        filters = {'lasttime': start, 'country': country.strip().upper() or None}
        with _Bot(api_name, api_token) as bot:
            found = bot._bulk(lambda ssid: bot.search(ssid=ssid, **filters), read_entries(ssids_path))
            errors = dict(bot.errors)
        self._data = OrderedDict()
        for ssid, r in found.items():
            networks = r.get('results') or []
            if len(networks) > 0:
                self._data[ssid] = [OrderedDict([
                    ('BSSID', n.get('netid')), ('Encryption', n.get('encryption')), ('Channel', n.get('channel')),
                    ('Place', ", ".join(str(n[k]) for k in ['road', 'city', 'country'] if n.get(k))),
                    ('Coordinates', "%s, %s" % (n.get('trilat'), n.get('trilong'))),
                    ('Last seen', (n.get('lasttime') or "").split("T")[0]),
                ]) for n in networks]
            if (r.get('totalResults') or 0) > len(networks):
                errors[ssid] = "only the first %d networks of %d are listed" % (len(networks), r['totalResults'])
        return findings("Wi-Fi networks found on WiGLE", self._data, errors)
