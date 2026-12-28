# Available jobs

!!! note "This page is for users"
    
    This page presents the available jobs and their parameters. It is aimed to show to a user of the WUI how to use these jobs.
    
    If you want sysadmin-oriented information, please consult [the related page](server.md). For developer-oriented information, please consult [the other related page](howto.md).

-----

Module | Checks | Status
--- | --- | ---
[Shell](#shell) | output of a command | disabled by default
[abuse.ch](#abusech) | hosts linked to malware | available, free key required
[Censys](#censys) | open ports, hostnames from certificates | available, token required
[Cert Spotter](#cert-spotter) | new certificates, hostnames from certificates | available
[GreyNoise](#greynoise) | hosts scanning the Internet | available
[Have I Been Pwned?](#have-i-been-pwned) | breached domains, pwned passwords | available
[Have I Been Sold?](#have-i-been-sold) | sold email addresses | disabled, service discontinued
[InternetDB](#internetdb) | open ports, potential vulnerabilities | available
[LeakIX](#leakix) | exposed services, leaks | available, free API key required
[Lookalike domains](#lookalike-domains) | registered domains that look like yours | available
[Netlas](#netlas) | open ports, software | available
[Nuclear Leaks](#nuclear-leaks) | breached domains | disabled, website not available
[Ransomware.live](#ransomwarelive) | victims of ransomware groups | available
[Shodan](#shodan) | open services | available, API key required
[Vulnerabilities](#vulnerabilities) | actual risk of vulnerabilities, vulnerable packages | available

A job is added in the *Jobs* section of the WUI, with its schedule. This one is in the timezone of the server, UTC by default (see [*Scheduler*](server.md#scheduler)), and has the syntax of Cron, e.g. `*/10` for every 10 minutes.

!!! warning "Arguments are not secret"
    
    The arguments of a job, including API keys, are stored in clear text in the database and shown to all the users.

Jobs taking a file as an argument use the data files managed in the *Files* section of the WUI. Such a file has one entry per line. Empty lines and lines starting with `#` are ignored ; if the first line starts with `#`, it is displayed as the description of the file.

In the files with networks (in CIDR notation), most services query the addresses one by one. The abuse.ch and Netlas jobs do not take networks, the Shodan job takes networks of any size and the other ones are limited to 256 addresses in total.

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

This module contains one job:

- *abuse.ch - Hosts linked to malware check*: It checks a list of IP addresses, hostnames and domains against [URLhaus](https://urlhaus.abuse.ch/) (URLs distributing malware) and [ThreatFox](https://threatfox.abuse.ch/) (indicators of compromise).

!!! note "Auth-Key required"
    
    This job requires an Auth-Key, for free on the [authentication portal of abuse.ch](https://auth.abuse.ch/).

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

## GreyNoise

This module contains one job:

- *GreyNoise - Hosts scanning the Internet check*: It checks whether your IP addresses were seen scanning the Internet, which is a sign of compromise.

!!! warning "Rate limit"
    
    The free searches are limited to about 50 addresses per week. Use a short list and a weekly schedule.

## Have I Been Pwned?

This module contains two jobs:

- *Have I Been Pwned? - Breached domains check*: It checks a list of email addresses or domains for known data breaches (having leaked addresses and passwords).

<p align="center"><img src="img/job_hibp-emails-check.png" alt="Have I Been Pwned? - Breached domains check"></p>

- *Have I Been Pwned? - Pwned passwords check*: It checks a list of passwords for publicly known ones.

<p align="center"><img src="img/job_hibp-passwords-check.png" alt="Have I Been Pwned? - Pwned passwords check"></p>

!!! note "k-Anonymity"
    
    This [service](https://haveibeenpwned.com/API/v3#PwnedPasswords) uses [k-anonymity](https://www.troyhunt.com/ive-just-launched-pwned-passwords-version-2/) to preserve privacy and prevent linking submitted passwords by only using the first 5 characters of the SHA1 hash.

## Have I Been Sold?

!!! warning "Not enabled anymore"
    
    The service was discontinued and its domain now belongs to a third party. This job is **disabled** and PyBots refuses to send email addresses to this domain.

This module contains one job:

- *Have I Been Sold - Emails check*: It checks a list of email addresses against a database of publicly sold emails (e.g. for advertising).

<p align="center"><img src="img/job_hibs-emails-check.png" alt="Have I Been Sold - Emails check"></p>

## InternetDB

This module contains one job:

- *InternetDB - Hosts, open ports and vulnerabilities check*: It checks a list of IP addresses and networks (in CIDR notation) for open ports and potential vulnerabilities, using the [free database of Shodan](https://internetdb.shodan.io/), then sorts these vulnerabilities by actual risk (see [*Vulnerabilities*](#vulnerabilities)).

The database is updated weekly and is free for non-commercial use only. The vulnerabilities are deduced from the versions of the software, hence some may already be fixed, e.g. by a Linux distribution that keeps the same version number.

## LeakIX

This module contains two jobs:

- *LeakIX - Hosts, exposed services and leaks check*: It checks a list of IP addresses and networks (in CIDR notation).
- *LeakIX - Domains, exposed services and leaks check*: It checks a list of domains, with their subdomains.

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

## Ransomware.live

This module contains two jobs:

- *Ransomware.live - Recent victims check*: It searches for a list of organizations, e.g. your suppliers, among the last 100 victims claimed by ransomware groups. This covers a few days only, hence it should run at least once a day.
- *Ransomware.live - All victims search*: It searches among all the known victims. It takes one minute per organization, because of the rate limit of the service.

An entry is the name or the domain of an organization. It must match whole words, e.g. `acme` finds *ACME Corp* but not *Acmeville*.

!!! warning "Personal use only"
    
    The free API of [Ransomware.live](https://www.ransomware.live/) is not for corporate or business use.

## Shodan

This module contains one job:

- *Shodan - Hosts and open services check*: It checks a list of IP addresses and networks (in CIDR notation) for publicly accessible services. It is more detailed than the job *Censys - Hosts and open ports check*.

<p align="center"><img src="img/job_shodan-hosts-ports-check.png" alt="Shodan - Hosts and open services check"></p>

!!! warning "API key required"
    
    This job requires that you subscribe on [Shodan](https://shodan.io/) and that you purchase an API key.

## Vulnerabilities

This module contains two jobs, needing no API key:

- *Vulnerabilities - Sort by actual risk*: It sorts a list of CVE identifiers, one per line. A notification is only sent when at least one is known to be exploited. The API key of the [NVD](https://nvd.nist.gov/developers/request-an-api-key) is optional but without it, a long list takes several minutes.
- *Vulnerabilities - Open source packages check*: It searches [OSV](https://osv.dev/) for the vulnerabilities of a list of packages, e.g. a requirements file or the output of `pip freeze`. Only the packages with an exact version (`name==version`) are checked, the other entries are listed in the report. Another ecosystem than PyPI can be given, e.g. `npm`, also with `name==version`.

The riskiest vulnerabilities come first: those known to be exploited ([KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)), especially by ransomware groups, then by probability of exploitation within 30 days ([EPSS](https://www.first.org/epss/)), then by severity.
