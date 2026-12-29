"""Jobs to sort vulnerabilities by actual risk."""
import re
from botscheduler import *
from datetime import datetime, timedelta, timezone
from pybots import CVEDBAPI, KEVAPI, VulnBot
from pybots.bots.security._common import BulkMixin
from pybots.core.utils.api import APIError


# a package with its exact version, optionally followed by extras, environment marker, options or comment
PACKAGE = re.compile(r"^([^\s\[=<>!~;,]+)(?:\[[^\]]*\])?\s*==\s*([^\s=*,;\\]+)\s*(?:$|;|\\|--|#)")


class _CVEDB(BulkMixin, CVEDBAPI):
    pass


def vulnerabilities_table(vulnerabilities, **columns):
    """ Make the rows of a table of vulnerabilities.

    :param vulnerabilities: list of vulnerabilities, as given by VulnBot
    :param columns:         functions getting the value of additional columns from a vulnerability
    """
    rows = []
    for v in vulnerabilities:
        row = OrderedDict([('Vulnerability', v['id'])])
        for name, function in columns.items():
            row[name.replace("_", " ")] = function(v)
        row['Exploited'] = "By ransomware" if v.get('ransomware') else "Yes" if v.get('exploited') else "Not known"
        row['Probability of exploitation'] = "" if v.get('epss') is None else "%.1f%%" % (100 * v['epss'])
        severity = [str(x) for x in [v.get('cvss'), (v.get('severity') or "").capitalize()] if x not in [None, ""]]
        row['Severity'] = " - ".join(severity)
        row['Summary'] = v.get('summary') or ""
        row['Required action'] = v.get('action') or ""
        rows.append(row)
    # leave out the empty columns
    return [OrderedDict((k, r[k]) for k in r if any(x[k] != "" for x in rows)) for r in rows]


def vulnerability_criticity(vulnerability):
    """ Get the criticity according to the actual risk: known exploitation, then its probability, then severity. """
    v = vulnerability
    severity, cvss = (v.get('severity') or "").lower(), v.get('cvss') or 0
    if v.get('exploited') or v.get('ransomware'):
        return "critical"
    if (v.get('epss') or 0) >= .1 or severity == "critical" or cvss >= 9:
        return "high"
    if severity == "high" or cvss >= 7 or not (severity or cvss):  # medium if unknown
        return "medium"
    return "low"


def add_vulnerabilities(job, vulnerabilities, prefix=""):
    """ Add vulnerabilities to the findings of a job. """
    for v in vulnerabilities:
        job.add_finding(prefix + v['id'], vulnerability_criticity(v), v.get('summary') or "")


class VulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Sort by actual risk",
        'criticity':      "medium",
        'notes':          "This will sort the vulnerabilities of the provided file: first those known to be exploited"
                          " (CISA KEV), then by probability of exploitation (EPSS), then by severity (NVD). A "
                          "notification is only sent when at least one is known to be exploited. The NVD API key is "
                          "optional but without it, a long list takes several minutes.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of CVE identifiers'},
                           {'type': 'string', 'description': 'NVD API key', 'optional': True}],
    }

    @report
    def run(self, cves_path, api_key="", **kwargs):
        with VulnBot(api_key or None) as bot:
            self._data = bot.from_list(*read_entries(cves_path))
            errors = bot.errors
        self._notify = any(v['exploited'] for v in self._data)
        add_vulnerabilities(self, self._data)
        return findings("Vulnerabilities, the riskiest first", vulnerabilities_table(self._data), errors)


class PackagesVulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Open source packages check",
        'criticity':      "medium",
        'notes':          "This will search OSV for the known vulnerabilities of the packages of the provided file, "
                          "e.g. a requirements file or the output of 'pip freeze', then sort them by actual risk. "
                          "Only the packages with an exact version (name==version) are checked.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of packages'},
                           {'type': 'string', 'description': 'Ecosystem, e.g. npm, Go or Maven ; PyPI by default',
                            'optional': True}],
    }

    @report
    def run(self, packages_path, ecosystem="", **kwargs):
        packages, errors = [], OrderedDict()
        for entry in read_entries(packages_path):
            m = PACKAGE.match(entry)
            if m:
                packages.append("%s==%s" % m.groups())
            elif not entry.startswith("--hash"):
                errors[entry] = "no exact version"
        with VulnBot() as bot:
            self._data = bot.from_packages(*packages, ecosystem=ecosystem or "PyPI")
            errors.update(bot.errors)
        fixed = lambda v: ", ".join("%s (fixed in %s)" % (p, ", ".join(f)) if f else p
                                    for p, f in v['packages'].items())
        table = vulnerabilities_table(self._data, Packages=fixed)
        for v in self._data:
            self.add_finding(v['id'], vulnerability_criticity(v), fixed(v))
        return findings("Vulnerable packages, the riskiest first", table, errors)


class NewExploitedVulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Newly exploited in products",
        'criticity':      "critical",
        'notes':          "This will list the vulnerabilities of the products of the provided file that were added to"
                          " the catalog of the CISA (KEV) during the last days, i.e. that are now known to be "
                          "exploited. The number of days should cover the time between two executions, e.g. 1 for a "
                          "daily job.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of vendors and products'},
                           {'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 365}],
    }

    @report
    def run(self, products_path, days, **kwargs):
        # each entry matches when all its words are in the name of the vendor or product, e.g. "cisco ios"
        words = lambda s: set(re.findall(r"\w+", s.lower()))
        products = [w for w in map(words, read_entries(products_path)) if w]
        start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        with KEVAPI() as api:
            self._data = [v for v in api.catalog() if v['dateAdded'] >= start and
                          any(p <= words(v['vendorProject'] + " " + v['product']) for p in products)]
        return findings("Newly exploited vulnerabilities", [OrderedDict([
            ('Vulnerability', v['cveID']), ('Added', v['dateAdded']), ('Vendor', v['vendorProject']),
            ('Product', v['product']),
            ('Used by ransomware', "Yes" if v.get('knownRansomwareCampaignUse') == "Known" else "Not known"),
            ('Summary', v.get('shortDescription')), ('Required action', v.get('requiredAction')),
        ]) for v in sorted(self._data, key=lambda v: v['dateAdded'], reverse=True)])


class ProductsVulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Riskiest of products",
        'criticity':      "medium",
        'notes':          "This will list the 20 vulnerabilities of each product of the provided file that are the "
                          "most likely to be exploited, whatever the version, using CVEDB from Shodan. The products "
                          "are named as in the CPE dictionary, e.g. nginx or http_server.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of products'}],
    }

    @report
    def run(self, products_path, **kwargs):
        def _check(product):
            try:
                return api.product(product.strip().lower().replace(" ", "_"))
            except APIError as e:
                if e.code == 404:
                    raise APIError("unknown product, or without vulnerability", 404)
                raise
        with _CVEDB() as api:
            self._data = api._bulk(_check, read_entries(products_path))
            errors = api.errors
        products = OrderedDict()
        for product, found in self._data.items():
            rows = [{
                'id': v['cve_id'], 'exploited': v.get('kev'), 'ransomware': v.get('ransomware_campaign') == "Known",
                'epss': v.get('epss'), 'cvss': v.get('cvss'), 'summary': v.get('summary'),
            } for v in found]
            products[product] = vulnerabilities_table(rows)
            add_vulnerabilities(self, rows, product + " - ")
        return findings("Riskiest vulnerabilities of the products", products, errors)
