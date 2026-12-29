"""A job to check the risk of hosts and URLs using Pulsedive."""
from botscheduler import *
from pybots import PulsediveBot


class PulsediveJob(JobBase):
    info = {
        'job_class_name': "Pulsedive - Risky hosts and URLs check",
        'criticity':      "medium",
        'notes':          "This will check the risk of the IP addresses, domains and URLs of the provided file. Only "
                          "those with at least a low risk are listed. The API key is optional but allows more "
                          "requests.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of IP addresses, domains and URLs'},
                           {'type': 'string', 'description': 'Pulsedive API key', 'optional': True}],
    }

    @report
    def run(self, indicators_path, api_key="", **kwargs):
        with PulsediveBot(api_key or None) as bot:
            self._data = bot.risks_from_list(*read_entries(indicators_path))
            errors = bot.errors
        indicators = OrderedDict()
        for indicator, d in sort_hosts(self._data).items():
            indicators[indicator] = OrderedDict((k, ", ".join(v) if isinstance(v, list) else v) for k, v in d.items())
            self.add_finding(indicator, d['Risk'], ", ".join(d.get('Threats') or d.get('Factors') or []))
        return findings("Risky hosts and URLs found on Pulsedive", indicators, errors)
