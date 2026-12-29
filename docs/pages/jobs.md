# Available jobs

This page explains how to use the jobs and lists them all. Each one is then detailed, with its arguments, a data file, the criticity of its findings, a request for the REST API and a sample report, in the page of its theme:

Theme | Services
--- | ---
[Hosts and open ports](jobs/hosts.md) | Censys, InternetDB, LeakIX, Netlas, Shodan, ZoomEye
[Domains and subdomains](jobs/domains.md) | Cert Spotter, DNSDB, domains, lookalike domains, SecurityTrails
[Leaks and exposed people](jobs/leaks.md) | DeHashed, Have I Been Pwned?, Hunter, Intelligence X
[Threats and reputation](jobs/threats.md) | abuse.ch, GreyNoise, Pulsedive, Ransomware.live, VirusTotal
[Vulnerabilities and default credentials](jobs/vulnerabilities.md) | KEV, EPSS, NVD, OSV, CVEDB, lists of default passwords
[Websites and wireless networks](jobs/websites.md) | certificates, security headers, PublicWWW, WiGLE
[Risk score and report](jobs/risk.md) | summary of the findings of all the other jobs
[Shell commands](jobs/shell.md) | any command, disabled by default

New here? Begin with the [jobs that need no account](examples.md#start-without-any-account).

## Data files

Most jobs check the entries of a data file, managed in the *Files* section of the [Web interface](usage.md#files). It is a text file with one entry per line:

```
# Public servers of ACME
192.0.2.10
192.0.2.11

# added in December
198.51.100.0/29
```

- The empty lines and those starting with `#` are ignored. If the first line starts with `#`, it is displayed as the description of the file.
- Only printable ASCII characters are accepted. Write an internationalized domain in Punycode, e.g. `xn--bcher-kva.example` for `bücher.example`.
- The extension must be `.dat`, `.lst`, `.raw` or `.txt`.
- The same file can be used by several jobs.

What an entry looks like depends on the job:

Entry | Example
--- | ---
IP address | `192.0.2.10`
Network, in CIDR notation | `198.51.100.0/29`
Domain | `example.com`, without `https://` nor `www.`
Server | `mail.example.com:993`
Hash of a file | `44d88612fea8a8f36de82e1278abb02f`
Vulnerability | `CVE-2021-44228`
Package | `requests==2.19.0`

!!! note "Networks"
    
    Most services query the addresses of a network one by one. The abuse.ch, Netlas, Pulsedive and VirusTotal jobs do not take networks, the Shodan and DNSDB jobs take networks of any size and the other ones are limited to 256 addresses in total, i.e. a `/24`.

## Schedules

A schedule has the five fields of Cron, in the timezone of the server, UTC by default (see [*Scheduler*](server.md#scheduler)):

Minute | Hour | Day | Month | Day of week | When
--- | --- | --- | --- | --- | ---
`0` | `6` | `*` | `*` | `*` | every day at 6:00
`*/10` | `*` | `*` | `*` | `*` | every 10 minutes
`30` | `8-18` | `*` | `*` | `mon-fri` | on weekdays, at half past each hour from 8:30 to 18:30
`0` | `7` | `*` | `*` | `mon,thu` | on Monday and Thursday at 7:00
`0` | `*/6` | `*` | `*` | `*` | at 0:00, 6:00, 12:00 and 18:00
`0` | `2` | `1` | `*` | `*` | on the first day of each month at 2:00
`0` | `2` | `last` | `*` | `*` | on the last day of each month at 2:00
`0` | `9` | `2nd tue` | `*` | `*` | on the second Tuesday of each month at 9:00

!!! warning "Differences with Cron"
    
    - `0` is Monday and `6` is Sunday. The names (`mon`, `tue`, ...) avoid mistakes.
    - When both the day and the day of the week are given, both must match, while Cron accepts any of them.
    - The *n*th weekday of a month is written in the field *day*: `2nd tue` with `*` as the day of the week, e.g. for the updates of Microsoft.

Choose the frequency according to the service:

- The databases about hosts are updated every few days: a weekly job is enough.
- A job with a *Number of days* must run as often as this number, e.g. every day with 1. With a longer period than the schedule, the same results come several times ; with a shorter one, some are missed.
- Two jobs run at the same time by default (see the option `--threadpool-size`): spread the long ones over the night.

## Reports

A report is made at each execution. It has one table per section, or per entry:

- *Nothing found* **in green** means that everything was checked.
- *Nothing found* in black comes with *Could not be checked*, which lists the entries that were refused and why, e.g. because of the rate limit of the service. **These entries may have a problem.**
- When all the entries are refused, e.g. because the API key is wrong, the execution fails and the report shows the error.
- The [risk score](#risk-score) comes last, with its gauge. *0/100* does not mean that everything was checked: look at *Could not be checked*.

The sample reports of this documentation use fictional data, with the [names](https://www.rfc-editor.org/rfc/rfc2606) and [addresses](https://www.rfc-editor.org/rfc/rfc5737) reserved for documentation. Their layout is simplified.

Error | Usual reason
--- | ---
`401`, `403` | wrong or expired API key, or feature not included in the plan
`402`, `429` | no credits left, or too many requests: wait, use a shorter list or a longer interval
`No response from ...` | service or network not available
`Bad domain name ...` | wrong entry in the data file, e.g. a URL instead of a domain

## Notifications

When the [emails are set up](server.md#notifications), a job sends its report **if it found something**. Some jobs only do it when there is a problem, as indicated in their description.

An email is also sent each time that a job fails, e.g. because its API key is not valid anymore, with the reason. The details are in the *Reports* section.

Email | When | Subject
--- | --- | ---
report of a job | it found something | title of the report
failure | a job failed | *Failed job:* and its name
[risk report](jobs/risk.md#the-report) | at each execution, i.e. as often as you want | *Risk score:* with the score and its criticity

## Risk score

Each job gives a [criticity](jobs/risk.md#criticity) to its findings, from which a risk score from 0 to 100 is computed. Add the job [*Risk report*](jobs/risk.md#risk-report-score-and-findings-of-all-the-jobs) for getting the overall score and all the findings by email every day, week or month.

## Your organization

Set the [profile of your organization](server.md#organization) (name, domains, sectors, countries) for highlighting what concerns it in the results, e.g. a ransomware attack in your sector.

## API keys

Many services require a key, given as an argument of the job. The table below tells which ones, and the page of each job tells where to get it.

!!! warning "Arguments are not secret"
    
    The arguments of a job, including API keys, are stored in clear text in the database and shown to all the users.

## List of the jobs

The class is the one to be used with the [REST API](api.md), with the prefix `jobs.`. The [criticity](jobs/risk.md#criticity) is the one of the findings ; `*` means that it can be different for each finding, as explained in the page of the job.

Job | Class | Criticity | Key
--- | --- | --- | ---
[Risk report - Score and findings of all the jobs](jobs/risk.md#risk-report-score-and-findings-of-all-the-jobs) | `risk.RiskReportJob` | - | no
[Censys - Hosts and open ports check](jobs/hosts.md#censys-hosts-and-open-ports-check) | `censys.CensysHostsCheckJob` | low | yes
[Censys - Hosts enumeration from available certificates](jobs/hosts.md#censys-hosts-enumeration-from-available-certificates) | `censys.CensysHostsEnumeration` | info | yes
[InternetDB - Hosts, open ports and vulnerabilities check](jobs/hosts.md#internetdb-hosts-open-ports-and-vulnerabilities-check) | `internetdb.InternetDBJob` | low * | no
[LeakIX - Hosts, exposed services and leaks check](jobs/hosts.md#leakix-hosts-exposed-services-and-leaks-check) | `leakix.LeakIXHostsJob` | low * | yes
[LeakIX - Domains, exposed services and leaks check](jobs/hosts.md#leakix-domains-exposed-services-and-leaks-check) | `leakix.LeakIXDomainsJob` | low * | yes
[LeakIX - Subdomains enumeration](jobs/hosts.md#leakix-subdomains-enumeration) | `leakix.LeakIXSubdomainsJob` | info | yes
[Netlas - Hosts and open ports check](jobs/hosts.md#netlas-hosts-and-open-ports-check) | `netlas.NetlasHostsCheckJob` | low | optional key
[Shodan - Hosts and open services check](jobs/hosts.md#shodan-hosts-and-open-services-check) | `shodan.ShodanHostsCheckJob` | low | yes
[Shodan - Subdomains enumeration](jobs/hosts.md#shodan-subdomains-enumeration) | `shodan.ShodanSubdomainsJob` | info | yes
[ZoomEye - Hosts and open ports check](jobs/hosts.md#zoomeye-hosts-and-open-ports-check) | `zoomeye.ZoomEyeHostsCheckJob` | low | yes
[Cert Spotter - New certificates check](jobs/domains.md#cert-spotter-new-certificates-check) | `certspotter.CertSpotterCertificatesJob` | low | optional key
[Cert Spotter - Hosts enumeration from certificates](jobs/domains.md#cert-spotter-hosts-enumeration-from-certificates) | `certspotter.CertSpotterHostsJob` | info | optional key
[DNSDB - Subdomains enumeration](jobs/domains.md#dnsdb-subdomains-enumeration) | `dnsdb.DNSDBSubdomainsJob` | info | yes
[DNSDB - Names pointing to addresses](jobs/domains.md#dnsdb-names-pointing-to-addresses) | `dnsdb.DNSDBAddressesJob` | info | yes
[Domains - Expiration check](jobs/domains.md#domains-expiration-check) | `domains.DomainExpirationJob` | high | no
[Domains - Email spoofing protection check](jobs/domains.md#domains-email-spoofing-protection-check) | `domains.EmailProtectionJob` | medium | no
[Lookalike domains - Registered domains check](jobs/domains.md#lookalike-domains-registered-domains-check) | `lookalike.LookalikeDomainsJob` | medium | no
[SecurityTrails - Subdomains enumeration](jobs/domains.md#securitytrails-subdomains-enumeration) | `securitytrails.SecurityTrailsSubdomainsJob` | info | yes
[SecurityTrails - Current and past addresses of hosts](jobs/domains.md#securitytrails-current-and-past-addresses-of-hosts) | `securitytrails.SecurityTrailsAddressesJob` | info | yes
[DeHashed - Leaked accounts of domains check](jobs/leaks.md#dehashed-leaked-accounts-of-domains-check) | `dehashed.DeHashedDomainsJob` | high | yes
[Have I Been Pwned? - Breached domains check](jobs/leaks.md#have-i-been-pwned-breached-domains-check) | `haveibeenpwned.HaveIBeenPwnedJob` | medium | no
[Have I Been Pwned? - Pwned passwords check](jobs/leaks.md#have-i-been-pwned-pwned-passwords-check) | `haveibeenpwned.PwnedPasswordsJob` | high | no
[Have I Been Pwned? - New breaches](jobs/leaks.md#have-i-been-pwned-new-breaches) | `haveibeenpwned.NewBreachesJob` | info * | no
[Have I Been Pwned? - Breached accounts check](jobs/leaks.md#have-i-been-pwned-breached-accounts-check) | `haveibeenpwned.PwnedAccountsJob` | high | yes
[Hunter - Public email addresses of domains](jobs/leaks.md#hunter-public-email-addresses-of-domains) | `hunter.HunterEmailsJob` | info | yes
[Intelligence X - New leaks and pastes check](jobs/leaks.md#intelligence-x-new-leaks-and-pastes-check) | `intelx.IntelXDocumentsJob` | medium | yes
[Intelligence X - Email addresses and hosts of domains](jobs/leaks.md#intelligence-x-email-addresses-and-hosts-of-domains) | `intelx.IntelXPhonebookJob` | info | yes
[abuse.ch - Hosts linked to malware check](jobs/threats.md#abusech-hosts-linked-to-malware-check) | `abusech.AbuseCHJob` | critical | yes
[abuse.ch - Malicious files check](jobs/threats.md#abusech-malicious-files-check) | `abusech.AbuseCHFilesJob` | high | yes
[GreyNoise - Hosts scanning the Internet check](jobs/threats.md#greynoise-hosts-scanning-the-internet-check) | `greynoise.GreyNoiseJob` | high | optional key
[Pulsedive - Risky hosts and URLs check](jobs/threats.md#pulsedive-risky-hosts-and-urls-check) | `pulsedive.PulsediveJob` | medium * | optional key
[Ransomware.live - Recent victims check](jobs/threats.md#ransomwarelive-recent-victims-check) | `ransomwarelive.RansomwareRecentVictimsJob` | high * | no
[Ransomware.live - All victims search](jobs/threats.md#ransomwarelive-all-victims-search) | `ransomwarelive.RansomwareVictimsJob` | medium * | no
[Ransomware.live - New victims of a country](jobs/threats.md#ransomwarelive-new-victims-of-a-country) | `ransomwarelive.RansomwareCountryJob` | info * | no
[Ransomware.live - New victims of your sector](jobs/threats.md#ransomwarelive-new-victims-of-your-sector) | `ransomwarelive.RansomwareSectorJob` | low * | no
[VirusTotal - Malicious URLs of hosts check](jobs/threats.md#virustotal-malicious-urls-of-hosts-check) | `virustotal.VirusTotalHostsJob` | high | yes
[VirusTotal - Malicious files check](jobs/threats.md#virustotal-malicious-files-check) | `virustotal.VirusTotalFilesJob` | high | yes
[Vulnerabilities - Sort by actual risk](jobs/vulnerabilities.md#vulnerabilities-sort-by-actual-risk) | `vulnerabilities.VulnerabilitiesJob` | medium * | optional key
[Vulnerabilities - Open source packages check](jobs/vulnerabilities.md#vulnerabilities-open-source-packages-check) | `vulnerabilities.PackagesVulnerabilitiesJob` | medium * | no
[Vulnerabilities - Newly exploited in products](jobs/vulnerabilities.md#vulnerabilities-newly-exploited-in-products) | `vulnerabilities.NewExploitedVulnerabilitiesJob` | critical | no
[Vulnerabilities - Riskiest of products](jobs/vulnerabilities.md#vulnerabilities-riskiest-of-products) | `vulnerabilities.ProductsVulnerabilitiesJob` | medium * | no
[Default credentials - Vendors check](jobs/vulnerabilities.md#default-credentials-vendors-check) | `defaultcredentials.DefaultCredentialsJob` | low | no
[Websites - TLS certificates check](jobs/websites.md#websites-tls-certificates-check) | `websites.CertificatesJob` | high | no
[Websites - Security headers check](jobs/websites.md#websites-security-headers-check) | `websites.SecurityHeadersJob` | low | no
[PublicWWW - Websites with a given source code](jobs/websites.md#publicwww-websites-with-a-given-source-code) | `publicwww.PublicWWWJob` | low | yes
[WiGLE - Wi-Fi networks with given names](jobs/websites.md#wigle-wi-fi-networks-with-given-names) | `wigle.WiGLENetworksJob` | low | yes
[Shell Command](jobs/shell.md#shell-command) | `shell.ShellCommand` | - | no, disabled by default
[Raw Shell Command](jobs/shell.md#raw-shell-command) | `shell.RawShellCommand` | - | no, disabled by default

Two other ones are [disabled](jobs/leaks.md#disabled-jobs) because their services do not exist anymore.
