"""A job to find the registered domains that look like given ones."""
from botscheduler import *
from pybots import LookalikeBot


def _records(lookalike, *types):
    # dnstwist gives the errors as records starting with an exclamation mark, e.g. "!ServFail"
    return ", ".join(r for t in types for r in lookalike.get(t, []) if not r.startswith("!"))


class LookalikeDomainsJob(JobBase):
    info = {
        'job_class_name': "Lookalike domains - Registered domains check",
        'criticity':      "medium",
        'notes':          "This will search for the registered domains that look like those of the provided file, e.g. "
                          "for phishing. It makes thousands of DNS lookups per domain, using the DNS servers of the "
                          "system, hence it can take several minutes.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, domains_path, **kwargs):
        with LookalikeBot() as bot:
            self._data = bot.lookalikes_from_list(*read_entries(domains_path))
        domains = OrderedDict()
        for domain, lookalikes in sorted(self._data.items()):
            domains[domain] = [OrderedDict([
                ('Domain', d['domain']), ('Algorithm', d['fuzzer']),
                ('Addresses', _records(d, 'dns_a', 'dns_aaaa')), ('Mail servers', _records(d, 'dns_mx')),
                ('Name servers', _records(d, 'dns_ns')),
            ]) for d in sorted(lookalikes, key=lambda d: d['domain']) if not organization.owns(d['domain'])]
        self._notify = any(domains.values())
        return findings("Registered lookalike domains", domains)
