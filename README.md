<p align="center"><img src="https://github.com/dhondta/bots-scheduler/raw/master/docs/pages/img/logo.png"></p>
<h1 align="center">Bots Scheduler <a href="https://twitter.com/intent/tweet?text=Bots Scheduler%20-%20A%20Web%20interface%20for%20scheduling%20cron-style%20OSINT%20tasks%20relying%20on%20Web%20services%20like%20Shodan,%20Censys%20or%20HaveIBeenPwned.%0D%0Ahttps%3a%2f%2fgithub%2ecom%2fdhondta%2fbots-scheduler%0D%0A&hashtags=python,cybersecurity,bots,infosec,webserver,cron,osint,taskscheduler,shodan,censys,haveibeenpwned"><img src="https://img.shields.io/badge/Tweet--lightgrey?logo=twitter&style=social" alt="Tweet" height="20"/></a></h1>
<h3 align="center">Schedule your OSINT task the Cron way with a Web interface.</h3>

[![Read The Docs](https://readthedocs.org/projects/bots-scheduler/badge/?version=latest)](https://bots-scheduler.readthedocs.io/en/latest/?badge=latest)
[![Build Status](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/tests.yml)
[![Security](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml/badge.svg)](https://github.com/dhondta/bots-scheduler/actions/workflows/security.yml)
[![License](https://img.shields.io/badge/license-AGPL%20v3-lightgrey.svg)](https://github.com/dhondta/bots-scheduler/blob/master/LICENSE)

This application is a scheduling system, originally based on [Nextdoor Scheduler](https://github.com/Nextdoor/ndscheduler/), that uses jobs templated upon [PyBots](https://github.com/dhondta/python-pybots). It especially focuses on tasks derived from security-related Web services like Shodan or Censys. Additionally, it protects its Web server with an authentication proxy based on [mitmproxy](https://github.com/mitmproxy/mitmproxy/).

It runs on Linux with Python 3.10 or later and stores its data with SQLite, MySQL or PostgreSQL:

```sh
$ git clone https://github.com/dhondta/bots-scheduler.git
$ cd bots-scheduler
$ pip install -r requirements.txt
$ ./bots-scheduler run
```

Then browse to `https://localhost:8888`. The default credentials are in `.htpasswd`, created at the first run: **change them** before exposing the server (see [*Installation*](https://bots-scheduler.readthedocs.io/en/latest/install.html)).

If you already use version 1.3 or older, read [*Upgrading*](https://bots-scheduler.readthedocs.io/en/latest/install.html#upgrading) first. For adding your own jobs, see [*How to make a job*](https://bots-scheduler.readthedocs.io/en/latest/howto.html).

## :sunglasses: Demonstrations

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/bots-scheduler/master/docs/pages/demos/running-the-server.gif" alt="Running the server from the command line"></p>

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/bots-scheduler/master/docs/pages/demos/auth-proxy.gif" alt="Authenticating with the reverse proxy"></p>

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/bots-scheduler/master/docs/pages/demos/presentation.gif" alt="Browsing the WUI panels"></p>

<p align="center"><img src="https://raw.githubusercontent.com/dhondta/bots-scheduler/master/docs/pages/demos/adding-and-running-jobs.gif" alt="Adding and running a job, inspecting the report"></p>

<p align="center"><a href="#"><img src="https://img.shields.io/badge/Back%20to%20top--lightgrey?style=social" alt="Back to top" height="20"/></a></p>
