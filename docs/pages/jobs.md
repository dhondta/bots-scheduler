# Available jobs

!!! note "This page is for users"
    
    This page presents the available jobs and their parameters. It is aimed to show to a user of the WUI how to use these jobs.
    
    If you want sysadmin-oriented information, please consult [the related page](server.md). For developer-oriented information, please consult [the other related page](howto.md).

-----

Module | Checks | Status
--- | --- | ---
[Shell](#shell) | output of a command | disabled by default
[Censys](#censys) | open ports, hostnames from certificates | disabled, API retired
[Have I Been Pwned?](#have-i-been-pwned) | breached domains, pwned passwords | available
[Have I Been Sold?](#have-i-been-sold) | sold email addresses | disabled, service discontinued
[Nuclear Leaks](#nuclear-leaks) | breached domains | disabled, website not available
[Shodan](#shodan) | open services | available, API key required

A job is added in the *Jobs* section of the WUI, with its schedule. This one is in the timezone of the server, UTC by default (see [*Scheduler*](server.md#scheduler)), and has the syntax of Cron, e.g. `*/10` for every 10 minutes.

!!! warning "Arguments are not secret"
    
    The arguments of a job, including API keys, are stored in clear text in the database and shown to all the users.

Jobs taking a file as an argument use the data files managed in the *Files* section of the WUI. Such a file has one entry per line. Empty lines and lines starting with `#` are ignored ; if the first line starts with `#`, it is displayed as the description of the file.

## Shell

!!! danger "Not enabled by default"
    
    Due to the obvious dangerousness of letting a user trigger OS commands, the following jobs are **disabled by default**. These can be enabled by editing `src/jobs/shell.py` and setting the `info` key `enabled` to `True`, then restarting the server.

This module contains two jobs:

- *Shell Command*: It runs an OS command tokenized into a list of arguments.

<p align="center"><img src="img/job_shell-command.png" alt="Shell Command"></p>

- *Raw Shell Command*: It runs a raw OS command.

<p align="center"><img src="img/job_raw-shell-command.png" alt="Raw Shell Command"></p>

-----

## Censys

!!! warning "Not enabled anymore"
    
    [PyBots](https://github.com/dhondta/python-pybots) uses the API v1 of Censys, which has been retired. These jobs are **disabled** until PyBots supports the API of the new Censys Platform.

This module contains two jobs:

- *Censys - Hosts and open ports check*: It checks a list of IP addresses and networks (in CIDR notation) for publicly accessible ports.

<p align="center"><img src="img/job_censys-hosts-ports-check.png" alt="Censys - Hosts and open ports check"></p>

- *Censys - Hosts enumeration from available certificates*: It checks a list of domain names for hostnames contained in public certificates.

!!! warning "API ID and secret required"
    
    These jobs require that you subscribe on [Censys](https://censys.io/) and that you ask for an API identifier and secret.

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

## Nuclear Leaks

!!! warning "Not enabled anymore"
    
    The website is not available anymore. This job is **disabled**.

This module contains one job:

- *NuclearLeaks - Breached domains check*: It checks a list of domains for known data breaches (having leaked addresses and passwords).

<p align="center"><img src="img/job_nuclearleaks-domains-check.png" alt="NuclearLeaks - Breached domains check"></p>

## Shodan

This module contains one job:

- *Shodan - Hosts and open services check*: It checks a list of IP addresses and networks (in CIDR notation) for publicly accessible services. It is more detailed than the job *Censys - Hosts and open ports check*.

<p align="center"><img src="img/job_shodan-hosts-ports-check.png" alt="Shodan - Hosts and open services check"></p>

!!! warning "API key required"
    
    This job requires that you subscribe on [Shodan](https://shodan.io/) and that you purchase an API key.

