# Bots Scheduler

[![Build Status](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml)
[![Security](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml)

Bots Scheduler runs security checks at regular times, like Cron, and is managed from a Web interface. Its jobs rely on [PyBots](https://github.com/dhondta/python-pybots) for querying Web services such as Shodan or Have I Been Pwned.

<p align="center"><img src="demos/presentation.gif" alt="Browsing the Web interface"></p>

The Web interface has four sections:

- *Jobs*: add, modify, pause, run or delete the scheduled jobs.
- *Reports*: see the executions of the jobs and their reports.
- *Files*: manage the data files used by the jobs, e.g. lists of IP addresses or domains.
- *Logs*: see who did what.

See [*Installation*](install.md) for running it, then [*Available jobs*](jobs.md) for what it can check.

## How it works

The launcher, relying on [Tinyscript](https://github.com/dhondta/tinyscript), installs the dependencies in a virtual environment and runs the server. This uses [APScheduler](https://apscheduler.readthedocs.io/en/stable/) for scheduling the jobs, [SQLAlchemy](https://www.sqlalchemy.org/) for storing them and [Tornado](https://www.tornadoweb.org/en/stable/) for the Web interface and the REST API.

The Web interface and the REST API come from [NdScheduler](https://github.com/Nextdoor/ndscheduler), on which this project relied until version 1.3. Since version 2.0, their code is part of this project (see the [`NOTICE`](https://github.com/dhondta/bots-scheduler/blob/master/NOTICE) file for its license). They have been enhanced for managing data files and for displaying formatted reports.

## Security features

This project also uses [mitmproxy](https://github.com/mitmproxy/mitmproxy) to protect the Web server with:

- an authentication proxy (currently relying on HTTP Basic Auth)
- HTTPS enforcement
- HTTP security headers
- audit logs with the authenticated username

!!! warning "All the users have the same rights"
    
    Any authenticated user can manage all the jobs and the data files, and see the arguments of the jobs, including API keys. Only give access to people that you trust.

## Documentation overview

The remainder of this documentation is structured as follows:

- [*Installation*](install.md): this section explains how to install and run the application.
- [*Server tuning*](server.md): this section is more sysadmin-oriented and presents application's running options.
- [*Available jobs*](jobs.md): this section is for users that want to manage job tasks in the Web user interface.
- [*How to make a job*](howto.md): this section is developer-oriented for defining a new job class.
- [*REST API*](api.md): this section is for using the application from scripts.
- [*Contributing*](contributing.md): this section explains how to report issues and test the project.
