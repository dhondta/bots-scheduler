# Bots Scheduler

[![Build Status](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml)
[![Security](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml)

Bots Scheduler runs security checks at regular times, like Cron, and is managed from a Web interface. Its jobs rely on [PyBots](https://github.com/dhondta/python-pybots) for querying Web services such as Shodan or Have I Been Pwned.

<p align="center"><img src="demos/presentation.gif" alt="Browsing the Web interface"></p>

The Web interface has four sections:

- *Jobs*: add, modify, pause, run or delete the scheduled jobs.
- *Reports*: see the executions of the jobs, their reports and their risk scores.
- *Files*: manage the data files used by the jobs, e.g. lists of IP addresses or domains.
- *Logs*: see who did what.

## What can it do?

Question | Job
--- | ---
Which of our ports are open to the Internet? | [InternetDB](jobs/hosts.md#internetdb), [Shodan](jobs/hosts.md#shodan), ...
Do we have servers that we forgot? | [Cert Spotter](jobs/domains.md#cert-spotter), [DNSDB](jobs/domains.md#dnsdb), ...
Is a certificate or a domain about to expire? | [Websites](jobs/websites.md#websites), [Domains](jobs/domains.md#domains)
Were our accounts leaked? | [Have I Been Pwned?](jobs/leaks.md#have-i-been-pwned), [Intelligence X](jobs/leaks.md#intelligence-x), ...
How bad is it, and is it getting better? | [Risk report](jobs/risk.md#the-report)
What should we patch first? | [Vulnerabilities](jobs/vulnerabilities.md#vulnerabilities)
Is one of our computers infected? | [GreyNoise](jobs/threats.md#greynoise), [abuse.ch](jobs/threats.md#abusech), ...
Was one of our suppliers attacked? | [Ransomware.live](jobs/threats.md#ransomwarelive)
Who is attacked in our sector? | [Ransomware.live](jobs/threats.md#ransomwarelive-new-victims-of-your-sector)
Does somebody imitate us? | [Lookalike domains](jobs/domains.md#lookalike-domains), [PublicWWW](jobs/websites.md#publicwww)

Each finding has a criticity, from which a [risk score](jobs/risk.md) is computed. The *Risk report* sends the overall score and all the findings by email, as often as you want:

<p align="center"><img src="img/ui_risk.png" alt="Risk report"></p>

See [*Installation*](install.md) for running it, then [*Using the Web interface*](usage.md) for a first job.

## How it works

The launcher, relying on [Tinyscript](https://github.com/dhondta/tinyscript), installs the dependencies in a virtual environment and runs the server. This uses [APScheduler](https://apscheduler.readthedocs.io/en/stable/) for scheduling the jobs, [SQLAlchemy](https://www.sqlalchemy.org/) for storing them and [Tornado](https://www.tornadoweb.org/en/stable/) for the Web interface and the REST API.

The Web interface and the REST API come from [NdScheduler](https://github.com/Nextdoor/ndscheduler), on which this project relied until version 1.3. Since version 2.0, their code is part of this project (see the [`NOTICE`](https://github.com/dhondta/bots-scheduler/blob/main/NOTICE) file for its license). They have been enhanced for managing data files and for displaying formatted reports.

## Security features

This project also uses [mitmproxy](https://github.com/mitmproxy/mitmproxy) to protect the Web server with:

- an authentication proxy (currently relying on HTTP Basic Auth)
- HTTPS enforcement
- HTTP security headers
- audit logs with the authenticated username

!!! warning "All the users have the same rights"
    
    Any authenticated user can manage all the jobs and the data files, see the content of these files, e.g. a list of passwords, and the arguments of the jobs, including API keys. Only give access to people that you trust.

## Documentation overview

The remainder of this documentation is structured as follows:

- [*Installation*](install.md): this section explains how to install and run the application.
- [*Server tuning*](server.md): this section is more sysadmin-oriented and presents application's running options.
- [*Using the Web interface*](usage.md): this section guides you for a first job.
- [*Available jobs*](jobs.md): this section details each job, with its arguments, an example of data file and a sample report.
- [*Risk score and report*](jobs/risk.md): this section explains the criticity of the findings, the risk score and how to get it by email.
- [*The bots*](bots.md): this section presents the robots on which the jobs rely, with an example for each one.
- [*Examples*](examples.md): this section gives sets of jobs for various needs and scripts for managing them.
- [*How to make a job*](howto.md): this section is developer-oriented for defining a new job class.
- [*REST API*](api.md): this section is for using the application from scripts.
- [*Contributing*](contributing.md): this section explains how to report issues and test the project.
