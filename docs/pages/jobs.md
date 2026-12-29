# Available jobs

!!! note "This page is for users"
    
    This page presents the available jobs and their parameters. It is aimed to show to a user of the WUI how to use these jobs.
    
    If you want sysadmin-oriented information, please consult [the related page](server.md). For developer-oriented information, please consult [the other related page](howto.md).

-----

Module | Checks | Status
--- | --- | ---
[Shell](#shell) | output of a command | disabled by default
[abuse.ch](#abusech) | hosts and files linked to malware | available, free key required
[Censys](#censys) | open ports, hostnames from certificates | available, token required
[Cert Spotter](#cert-spotter) | new certificates, hostnames from certificates | available
[Default credentials](#default-credentials) | default credentials of vendors | available
[DeHashed](#dehashed) | leaked accounts | available, paid API key required
[DNSDB](#dnsdb) | subdomains, names pointing to addresses | available, API key required
[Domains](#domains) | expiration, protection against email spoofing | available
[GreyNoise](#greynoise) | hosts scanning the Internet | available
[Have I Been Pwned?](#have-i-been-pwned) | breached domains, new breaches, pwned passwords, breached accounts | available, paid API key required for the accounts
[Have I Been Sold?](#have-i-been-sold) | sold email addresses | disabled, service discontinued
[Hunter](#hunter) | public email addresses | available, free API key required
[Intelligence X](#intelligence-x) | new leaks and pastes, email addresses and hosts | available, API key required
[InternetDB](#internetdb) | open ports, potential vulnerabilities | available
[LeakIX](#leakix) | exposed services, leaks, subdomains | available, free API key required
[Lookalike domains](#lookalike-domains) | registered domains that look like yours | available
[Netlas](#netlas) | open ports, software | available
[Nuclear Leaks](#nuclear-leaks) | breached domains | disabled, website not available
[PublicWWW](#publicwww) | websites with a given source code | available, paid plan required
[Pulsedive](#pulsedive) | risk of hosts and URLs | available
[Ransomware.live](#ransomwarelive) | victims of ransomware groups | available
[SecurityTrails](#securitytrails) | subdomains, past addresses of hosts | available, API key required
[Shodan](#shodan) | open services, subdomains | available, API key required
[VirusTotal](#virustotal) | malicious URLs of hosts, malicious files | available, free API key required
[Vulnerabilities](#vulnerabilities) | actual risk of vulnerabilities, products, vulnerable packages | available
[Websites](#websites) | TLS certificates, security headers | available
[WiGLE](#wigle) | Wi-Fi networks | available, free account required
[ZoomEye](#zoomeye) | open ports, software | available, API key required

A job is added in the *Jobs* section of the WUI, with its schedule. This one is in the timezone of the server, UTC by default (see [*Scheduler*](server.md#scheduler)), and has the syntax of Cron, e.g. `*/10` for every 10 minutes.

!!! warning "Arguments are not secret"
    
    The arguments of a job, including API keys, are stored in clear text in the database and shown to all the users.

Jobs taking a file as an argument use the data files managed in the *Files* section of the WUI. Such a file has one entry per line. Empty lines and lines starting with `#` are ignored ; if the first line starts with `#`, it is displayed as the description of the file.

In the files with networks (in CIDR notation), most services query the addresses one by one. The abuse.ch and Netlas jobs do not take networks, the Shodan and DNSDB jobs take networks of any size and the other ones are limited to 256 addresses in total.

When a service refuses some of the entries, e.g. because of its rate limit, most reports end with a section *Could not be checked*. *Nothing found* is only in green when everything was checked.

## Shell

!!! danger "Not enabled by default"
    
    Due to the obvious dangerousness of letting a user trigger OS commands, the following jobs are **disabled by default**. These can be enabled by editing `src/jobs/shell.py` and setting the `info` key `enabled` to `True`, then restarting the server.

This module contains two jobs:

- *Shell Command*: It runs an OS command tokenized into a list of arguments.

<p align="center"><img src="img/job_shell-command.png" alt="Shell Command"></p>

- *Raw Shell Command*: It runs a raw OS command.

<p align="center"><img src="img/job_raw-shell-command.png" alt="Raw Shell Command"></p>

-----

## abuse.ch

This module contains two jobs:

- *abuse.ch - Hosts linked to malware check*: It checks a list of IP addresses, hostnames and domains against [URLhaus](https://urlhaus.abuse.ch/) (URLs distributing malware) and [ThreatFox](https://threatfox.abuse.ch/) (indicators of compromise).
- *abuse.ch - Malicious files check*: It checks a list of MD5 or SHA-256 hashes of files against the same services.

!!! note "Auth-Key required"
    
    These jobs require an Auth-Key, for free on the [authentication portal of abuse.ch](https://auth.abuse.ch/).

## Censys

This module contains two jobs:

- *Censys - Hosts and open ports check*: It checks a list of IP addresses and networks (in CIDR notation) for publicly accessible ports. Each address consumes credits.
- *Censys - Hosts enumeration from available certificates*: It checks a list of domain names for hostnames contained in public certificates. It does not work with a free account ; the [Cert Spotter](#cert-spotter) job is a free alternative.

!!! warning "Personal access token required"
    
    These jobs require an account on the [Censys Platform](https://platform.censys.io/) and a personal access token. With a paid account, also fill in the organization ID to use its credits. The API identifier and secret of the previous API do not work anymore.

## Cert Spotter

This module contains two jobs, relying on the logs of [Certificate Transparency](https://certificate.transparency.dev/):

- *Cert Spotter - New certificates check*: It lists the certificates issued in the last days for a list of domains and their subdomains, e.g. for detecting a certificate that you did not ask for. Set the number of days according to the schedule, e.g. 1 for a daily job.
- *Cert Spotter - Hosts enumeration from certificates*: It lists the hostnames contained in the unexpired certificates of a list of domains.

The API key is optional. Without it, the service only allows 10 requests per minute and 100 per hour.

## Default credentials

This module contains one job:

- *Default credentials - Vendors check*: It lists the publicly known default credentials for a list of vendors, e.g. `cisco`, to check that these were changed on your devices. It does not connect to any device.

## DeHashed

This module contains one job:

- *DeHashed - Leaked accounts of domains check*: It searches for the leaked accounts of a list of domains, up to 1000 per domain. The report tells whether a password or its hash was leaked but does not include it, as the reports are shown to all the users.

!!! warning "API key required"
    
    This job requires a paid API key from [DeHashed](https://dehashed.com/).

## DNSDB

This module contains two jobs, relying on the history of the DNS records collected by [DNSDB](https://docs.domaintools.com/api/dnsdb/):

- *DNSDB - Subdomains enumeration*: It lists the names of a list of domains that were seen during the last days.
- *DNSDB - Names pointing to addresses*: It lists the names that pointed to a list of IP addresses or networks (in CIDR notation) during the last days, e.g. for finding forgotten ones.

Each entry of the list consumes a query and is limited to 1000 records ; the report tells when there are more.

!!! note "API key required"
    
    These jobs require an API key from DomainTools.

## Domains

This module contains two jobs, needing no account:

- *Domains - Expiration check*: It checks when a list of domains expire, using RDAP (the successor of Whois). A notification is only sent when a domain expires within the given number of days. Some registries do not provide the date, e.g. those of `.be` and `.eu` ; these domains are listed as *Could not be checked*.
- *Domains - Email spoofing protection check*: It checks the SPF and DMARC records of a list of domains. A notification is only sent when there is a problem. Give the registered domains, e.g. `example.com`, as a subdomain can rely on the DMARC record of its parent domain, which is not checked.

## GreyNoise

This module contains one job:

- *GreyNoise - Hosts scanning the Internet check*: It checks whether your IP addresses were seen scanning the Internet, which is a sign of compromise.

!!! warning "Rate limit"
    
    The free searches are limited to about 50 addresses per week. Use a short list and a weekly schedule.

## Have I Been Pwned?

This module contains four jobs:

- *Have I Been Pwned? - Breached domains check*: It checks a list of email addresses or domains for known data breaches (having leaked addresses and passwords).

<p align="center"><img src="img/job_hibp-emails-check.png" alt="Have I Been Pwned? - Breached domains check"></p>

- *Have I Been Pwned? - Pwned passwords check*: It checks a list of passwords for publicly known ones.

<p align="center"><img src="img/job_hibp-passwords-check.png" alt="Have I Been Pwned? - Pwned passwords check"></p>

- *Have I Been Pwned? - New breaches*: It lists the breaches of any website added during the last days. Set the number of days according to the schedule, e.g. 1 for a daily job.
- *Have I Been Pwned? - Breached accounts check*: It searches for the breaches and pastes containing the email addresses of a list. It requires a paid [API key](https://haveibeenpwned.com/API/Key) and takes 12 seconds per address, as the cheapest subscription only allows 10 requests per minute.

!!! note "k-Anonymity"
    
    This [service](https://haveibeenpwned.com/API/v3#PwnedPasswords) uses [k-anonymity](https://www.troyhunt.com/ive-just-launched-pwned-passwords-version-2/) to preserve privacy and prevent linking submitted passwords by only using the first 5 characters of the SHA1 hash.

## Have I Been Sold?

!!! warning "Not enabled anymore"
    
    The service was discontinued and its domain now belongs to a third party. This job is **disabled** and PyBots refuses to send email addresses to this domain.

This module contains one job:

- *Have I Been Sold - Emails check*: It checks a list of email addresses against a database of publicly sold emails (e.g. for advertising).

<p align="center"><img src="img/job_hibs-emails-check.png" alt="Have I Been Sold - Emails check"></p>

## Hunter

This module contains one job:

- *Hunter - Public email addresses of domains*: It lists the professional email addresses found on public web pages for a list of domains, with their sources. These are the most exposed to phishing.

!!! note "API key required"
    
    This job requires an API key, for free with an account on [Hunter](https://hunter.io/). The free accounts can only get 10 addresses per domain. The searches consume credits.

## Intelligence X

This module contains two jobs:

- *Intelligence X - New leaks and pastes check*: It searches the leaks, the pastes and the darknet for the documents of the last days that mention a list of terms, i.e. email addresses, domains, URLs or IP addresses. Set the number of days according to the schedule, e.g. 1 for a daily job.
- *Intelligence X - Email addresses and hosts of domains*: It lists the email addresses and hosts of a list of domains found in the archives.

Each search is limited to 100 results ; the report tells when there may be more. The content of the documents is left out of the reports, as these are shown to all the users. It can be consulted on the website.

!!! note "API key required"
    
    These jobs require an API key from the [account page](https://intelx.io/account?tab=developer). What can be searched depends on its license.

## InternetDB

This module contains one job:

- *InternetDB - Hosts, open ports and vulnerabilities check*: It checks a list of IP addresses and networks (in CIDR notation) for open ports and potential vulnerabilities, using the [free database of Shodan](https://internetdb.shodan.io/), then sorts these vulnerabilities by actual risk (see [*Vulnerabilities*](#vulnerabilities)).

The database is updated weekly and is free for non-commercial use only. The vulnerabilities are deduced from the versions of the software, hence some may already be fixed, e.g. by a Linux distribution that keeps the same version number.

## LeakIX

This module contains three jobs:

- *LeakIX - Hosts, exposed services and leaks check*: It checks a list of IP addresses and networks (in CIDR notation).
- *LeakIX - Domains, exposed services and leaks check*: It checks a list of domains, with their subdomains.
- *LeakIX - Subdomains enumeration*: It lists the known subdomains of a list of domains.

The content of the leaks is left out of the reports, as these are shown to all the users. It can be consulted on the website.

!!! note "API key required"
    
    These jobs require an account on [LeakIX](https://leakix.net/) and an API key, for free.

## Lookalike domains

This module contains one job:

- *Lookalike domains - Registered domains check*: It searches for the registered domains that look like yours, e.g. for phishing. It relies on [dnstwist](https://github.com/elceef/dnstwist) and only makes DNS lookups, thousands per domain, which can take several minutes.

## Netlas

This module contains one job:

- *Netlas - Hosts and open ports check*: It checks a list of IP addresses and domain names for open ports and software.

The API key is optional. The free accounts of [Netlas](https://netlas.io/) are limited to 50 requests per day, for non-commercial use only.

## Nuclear Leaks

!!! warning "Not enabled anymore"
    
    The website is not available anymore. This job is **disabled**.

This module contains one job:

- *NuclearLeaks - Breached domains check*: It checks a list of domains for known data breaches (having leaked addresses and passwords).

<p align="center"><img src="img/job_nuclearleaks-domains-check.png" alt="NuclearLeaks - Breached domains check"></p>

## PublicWWW

This module contains one job:

- *PublicWWW - Websites with a given source code*: It searches for the websites whose source code matches a list of [queries](https://publicwww.com/docs/query-syntax/), one per line, e.g. for finding phishing copies of your website from its analytics identifier. Put the text in double quotes for an exact match. A dash excludes a text, e.g. `"UA-12345-1" -"text only on my website"`.

The report lists the 100 most popular websites of each query.

!!! warning "Paid plan required"
    
    This job requires the API token of a paid plan of [PublicWWW](https://publicwww.com/).

## Pulsedive

This module contains one job:

- *Pulsedive - Risky hosts and URLs check*: It checks a list of IP addresses, domains and URLs. Only those with at least a low risk are listed.

The API key of [Pulsedive](https://pulsedive.com/) is optional. Without it, the number of requests is more limited.

## Ransomware.live

This module contains three jobs:

- *Ransomware.live - Recent victims check*: It searches for a list of organizations, e.g. your suppliers, among the last 100 victims claimed by ransomware groups. This covers a few days only, hence it should run at least once a day.
- *Ransomware.live - All victims search*: It searches among all the known victims. It takes one minute per organization, because of the rate limit of the service.
- *Ransomware.live - New victims of a country*: It lists the victims of a country, given by its code (e.g. `BE`), discovered during the last days. The service only provides the last ones (about 200) ; the report tells when these do not cover the whole period.

In the lists of organizations, an entry is the name or the domain of an organization. It must match whole words, e.g. `acme` finds *ACME Corp* but not *Acmeville*.

!!! warning "Personal use only"
    
    The free API of [Ransomware.live](https://www.ransomware.live/) is not for corporate or business use.

## SecurityTrails

This module contains two jobs:

- *SecurityTrails - Subdomains enumeration*: It lists the known subdomains of a list of domains.
- *SecurityTrails - Current and past addresses of hosts*: It lists the IPv4 addresses that a list of hosts have, or had, e.g. for finding a server that can still be reached without going through its protection (CDN, firewall, ...).

For the domains with many subdomains, the service only gives some of them.

!!! note "API key required"
    
    These jobs require an API key from [SecurityTrails](https://securitytrails.com/). The number of requests per month is limited.

## Shodan

This module contains two jobs:

- *Shodan - Hosts and open services check*: It checks a list of IP addresses and networks (in CIDR notation) for publicly accessible services. It is more detailed than the job *Censys - Hosts and open ports check*.

<p align="center"><img src="img/job_shodan-hosts-ports-check.png" alt="Shodan - Hosts and open services check"></p>

- *Shodan - Subdomains enumeration*: It lists the DNS records of a list of domains and their subdomains. It requires a paid plan and consumes a query credit per domain.

!!! warning "API key required"
    
    These jobs require that you subscribe on [Shodan](https://shodan.io/) and that you purchase an API key.

## VirusTotal

This module contains two jobs:

- *VirusTotal - Malicious URLs of hosts check*: It checks a list of IPv4 addresses and domains for URLs detected as malicious.
- *VirusTotal - Malicious files check*: It checks a list of hashes (MD5, SHA-1 or SHA-256). No file is sent.

!!! note "API key required"
    
    These jobs require an API key, for free with an account on [VirusTotal](https://www.virustotal.com/). It is limited to 4 requests per minute, for non-commercial use only.

## Vulnerabilities

This module contains four jobs, needing no API key:

- *Vulnerabilities - Sort by actual risk*: It sorts a list of CVE identifiers, one per line. A notification is only sent when at least one is known to be exploited. The API key of the [NVD](https://nvd.nist.gov/developers/request-an-api-key) is optional but without it, a long list takes several minutes.
- *Vulnerabilities - Open source packages check*: It searches [OSV](https://osv.dev/) for the vulnerabilities of a list of packages, e.g. a requirements file or the output of `pip freeze`. Only the packages with an exact version (`name==version`) are checked, the other entries are listed in the report. Another ecosystem than PyPI can be given, e.g. `npm`, also with `name==version`.
- *Vulnerabilities - Newly exploited in products*: It lists the vulnerabilities added to the KEV catalog during the last days for a list of vendors and products. An entry matches when all its words are in the name of the vendor or product, e.g. `cisco` or `cisco ios`.
- *Vulnerabilities - Riskiest of products*: It lists the 20 vulnerabilities of each product that are the most likely to be exploited, whatever their version, using [CVEDB](https://cvedb.shodan.io/). The products are named as in the CPE dictionary, e.g. `nginx` or `http_server`.

The riskiest vulnerabilities come first: those known to be exploited ([KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)), especially by ransomware groups, then by probability of exploitation within 30 days ([EPSS](https://www.first.org/epss/)), then by severity.

## Websites

This module contains two jobs, needing no account. They connect to the servers of the list from the scheduling server, hence they also work for internal ones:

- *Websites - TLS certificates check*: It checks the certificates of a list of servers, given as `host` or `host:port` (443 by default). A notification is only sent when a certificate is not trusted, has expired or expires within the given number of days.
- *Websites - Security headers check*: It checks a list of websites, given as a host or a URL, for the HTTP headers that protect their visitors. A notification is only sent when there is a problem.

## WiGLE

This module contains one job:

- *WiGLE - Wi-Fi networks with given names*: It lists the access points that use one of the given network names (SSID) and that were seen by the users of [WiGLE](https://wigle.net/) during the last days, with their encryption and location. This helps to find one that imitates your network or that is badly protected. The names must match exactly. The country code is optional.

The report lists up to 100 access points per name.

!!! note "Account required"
    
    This job requires the API name and token shown on the [account page](https://wigle.net/account), for free for non-commercial use only. The number of requests per day is limited.

## ZoomEye

This module contains one job:

- *ZoomEye - Hosts and open ports check*: It checks a list of IP addresses and networks (in CIDR notation) for open ports and software.

!!! note "API key required"
    
    This job requires an API key from [ZoomEye](https://www.zoomeye.ai/). The results consume points.
