"""Jobs to sort vulnerabilities by actual risk."""
import re
from botscheduler import *
from pybots import VulnBot


# a package with its exact version, optionally followed by extras, environment marker, options or comment
PACKAGE = re.compile(r"^([^\s\[=<>!~;,]+)(?:\[[^\]]*\])?\s*==\s*([^\s=*,;\\]+)\s*(?:$|;|\\|--|#)")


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


class VulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Sort by actual risk",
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
        return findings("Vulnerabilities, the riskiest first", vulnerabilities_table(self._data), errors)


class PackagesVulnerabilitiesJob(JobBase):
    info = {
        'job_class_name': "Vulnerabilities - Open source packages check",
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
        return findings("Vulnerable packages, the riskiest first", table, errors)
