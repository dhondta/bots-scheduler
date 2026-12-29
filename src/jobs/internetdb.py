"""A job to check hosts using InternetDB, the free database of Shodan."""
from botscheduler import *
from jobs.vulnerabilities import vulnerabilities_table, vulnerability_criticity
from pybots import InternetDBBot, VulnBot
from pybots.core.utils.api import APIError


class InternetDBJob(JobBase):
    info = {
        'job_class_name': "InternetDB - Hosts, open ports and vulnerabilities check",
        'criticity':      "low",
        'notes':          "This will look hosts up in InternetDB, the free database of Shodan, updated weekly, then "
                          "sort their potential vulnerabilities by actual risk. You must specify a file with a list "
                          "of IP addresses or networks (in CIDR notation), up to 256 addresses. No API key is needed "
                          "but the use must be non-commercial.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of IP addresses or networks'}],
    }

    @report
    def run(self, ips_path, **kwargs):
        with InternetDBBot() as bot:
            self._data = bot.hosts_from_list(*read_entries(ips_path))
            errors = dict(bot.errors)
        hosts, affected = OrderedDict(), {}
        for ip, d in sort_hosts(self._data).items():
            hosts[ip] = OrderedDict([
                ('Ports', ", ".join(map(str, sorted(d.get('ports') or [])))),
                ('Hostnames', ", ".join(d.get('hostnames') or [])),
                ('Software', ", ".join(d.get('cpes') or [])),
                ('Tags', ", ".join(d.get('tags') or [])),
                ('Potential vulnerabilities', len(d.get('vulns') or [])),
            ])
            for vulnerability in d.get('vulns') or []:
                affected.setdefault(vulnerability, []).append(ip)
        # some vulnerabilities can have another type of identifier, e.g. MS15-034
        cves, others = [v for v in affected if v.startswith("CVE-")], [v for v in affected if not v.startswith("CVE-")]
        entries = [{'id': i} for i in others]
        if cves:
            try:
                with VulnBot() as bot:
                    entries = bot.from_list(*cves, details=False) + entries
                    errors.update(bot.errors)
            except APIError as e:  # the hosts are still worth being reported
                entries = [{'id': i} for i in cves] + entries
                errors['Risk of the vulnerabilities'] = str(e)
        for ip, d in hosts.items():
            self.add_finding(ip, details="Ports: " + d['Ports'])
        for e in entries:  # one level lower, as these are only potential
            level = {'critical': "high", 'high': "medium"}.get(vulnerability_criticity(e), "low")
            self.add_finding(e['id'], level, "Potential, on " + ", ".join(affected[e['id']]))
        items = findings("Hosts found on InternetDB", hosts, errors)
        if entries:
            items[2:2] = [Section("Potential vulnerabilities, the riskiest first"),
                          Text("These are deduced from the versions of the software, hence they may already be fixed."),
                          Data(vulnerabilities_table(entries, Hosts=lambda e: ", ".join(affected[e['id']])))]
        return items
