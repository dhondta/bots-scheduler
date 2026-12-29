# How to make a job

!!! note "This page is for developers"
    
    This page explains how to create new jobs for integration into the project. It is aimed to show to a developer some steps to successfully make a new job.
    
    If you want sysadmin-oriented information, please consult [the related page](server.md). For user-oriented information, please consult [the other related page](jobs.md).

-----

## Overview

The plugin architecture of this project relies on the jobs folder(s), configurable through the `--jobs` option of the *basic options* (see [the *Server tuning* section](server.md)). These jobs folders are Python packages to be imported by the main application. They are given by name, not by path, and searched in the `src` folder, which holds the available jobs (`src/jobs`), then at the root of the project. Put your own folders at the root.

```sh
$ ./bots-scheduler run [...] --jobs my-jobs-folder --jobs my-other-jobs-folder
```

A folder can contain job class definitions in Python modules that will be dynamically loaded.

!!! warning "Moving or renaming a job class"
    
    The scheduled jobs refer to their class with its folder, module and name, e.g. `jobs.shell.ShellCommand`. If one of these changes, the scheduled jobs that use it are not displayed anymore and their executions fail.

## A first job

Create a folder at the root of the project, e.g. `myjobs`, with this module named `dns.py`:

```python
"""A job to resolve domain names."""
import socket
from botscheduler import *


class ResolveJob(JobBase):
    info = {
        'job_class_name': "DNS - Domains resolution",
        'notes':          "This will resolve the domain names of the provided file.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, domains_path, **kwargs):
        addresses = {}
        for domain in read_entries(domains_path):
            try:
                addresses[domain] = socket.gethostbyname(domain)
            except OSError:
                addresses[domain] = "not found"
        return Section("Domains"), Data(addresses)
```

Then start the server with this folder:

```sh
$ ./bots-scheduler run --jobs myjobs
```

*DNS - Domains resolution* is now in the list of job classes when adding a job. The server must be restarted after each change of a module.

## Job class template

`JobBase` can be subclassed as many times as needed without having each proxy class being captured as a usable job class. In other words, only leaf job classes in the inheritance tree are loaded.

The following snippet shows a job class template:

```python
from botscheduler import *

class TestJob(JobBase):
    info = {
        'job_class_name':    "This will be displayed as the job class name",
        'notes':             "This will do something",
        'arguments':         [],
        'example_arguments': "",
        'report_title':      "An example report",
        'criticity':         "medium",
        'enabled':           True,
    }

    @report
    def run(self, *args, **kwargs):
        # do something
        # compute report_items here
        return item1, item2, ...
```

In this template, we notice:

- The wildcard import from `botscheduler`, required for the `JobBase`, particular decorators and report object classes.
- The job metadata in the `info` dictionary, holding job's information for display in the WUI.
- The `run` method, decorated with the `report` decorator, returning a list of report objects.

For the job information, note that:

- `job_class_name` is displayed in the dropdown list when adding or modifying a job. Beware of name clashes as multiple classes can be defined at different locations, thus having a unique job class string (e.g. `jobs.shell.ShellCommand` and `my-jobs-folder.myjob.ShellCommand`) while being displayed as the same name in the WUI.
- `arguments` is a list of dictionaries, one per argument, with the `type` and `description` fields (see [*Arguments*](#arguments)). The descriptions are displayed in the WUI as help when adding or modifying a job.
- `report_title` holds a static report title but can be omitted if the first return value of the `run` method is itself a title report object.
- `criticity` is the level of what the job finds: `info`, `low`, `medium` (default), `high` or `critical` (see [*Criticity*](#criticity)).
- `enabled` is `True` by default for any job class. It can thus be omitted for enabled jobs but must be included for disabling one (e.g. `shell.RawShellCommand`).

!!! note "Jobs visibility"
    
    A job that has its `enabled` property set to `False` is not visible at all in the WUI: neither in the *Jobs* section, nor in the *Reports* and *Logs* sections. It does not run anymore if it is already scheduled.
    
    <p align="center"><table><tbody><tr><td>
    <img src="img/shell-commands-enabled.png" alt="Shell commands enabled">
    In this example, job executions and related audit logs will be viewable.
    </td><td>
    <img src="img/shell-commands-disabled.png" alt="Shell commands disabled">
    In this example, job executions and related audit logs will NOT be viewable.
    </td></tr></tbody></table></p>

## Arguments

The arguments of a job class are given to its `run` method in the same order. Their type sets how they are filled in:

Type | Field in the WUI | Value given to `run`
--- | --- | ---
`string` | text | string
`bool` | checkbox | `True` or `False`
`range` | slider, tuned with the optional fields `min` (0), `max` (10) and `step` (1) of the argument | number
`file` | list of the data files | absolute path to the file
`list` | text in JSON, e.g. `["a", 1]` | list ; if it is the only argument of the job class, its items are the arguments

A `string` with `'optional': True` can be left empty in the WUI. Put it last and give it a default value in `run`, e.g. for an API key that is not mandatory:

```python
'arguments': [{'type': 'file', 'description': 'Path to the list of domain names'},
              {'type': 'string', 'description': 'API key', 'optional': True}],
[...]
def run(self, domains_path, api_key="", **kwargs):
```

## Criticity

The [risk score](jobs/risk.md#risk-score) of an execution is computed from its findings. By default, these are the rows of the data given to `findings`, or else of `self._data`, with the criticity of the job class. There is none when the job sets `self._notify` to `False`.

For choosing what is a finding, or for a criticity that depends on it, use `self.add_finding(title, criticity=None, details="")`:

```python
"""A job to check the free space of folders."""
import shutil
from botscheduler import *


class DiskJob(JobBase):
    info = {
        'job_class_name': "Disk - Free space",
        'notes':          "This will check the free space of the folders of the provided file.",
        'criticity':      "low",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of folders'}],
    }

    @report
    def run(self, folders_path, **kwargs):
        used, errors = check_each(shutil.disk_usage, read_entries(folders_path))
        self._data = {folder: "%d%%" % (100 * u.used / u.total) for folder, u in used.items()}
        for folder, u in used.items():
            if u.used > .8 * u.total:
                self.add_finding(folder, "high" if u.used > .95 * u.total else None, "used at " + self._data[folder])
        self._notify = any(u.used > .8 * u.total for u in used.values())
        return findings("Used space", self._data, errors)
```

- Keep the same title for the same finding, as the risk report uses it for merging the executions. Put what changes in the details, e.g. a number of days.
- Call it for each problem only: what is fine must not be a finding.
- Do not put secrets in it, as the findings are stored in the database and sent by email.
- `None` is the criticity of the job class.

To change the criticity of an available job, make a job class that inherits from it, in your own folder. It replaces the original one in the list. The jobs that use the original class are then hidden but still run: delete them first, then add them again with the new class.

```python
from botscheduler import *
from jobs.websites import SecurityHeadersJob


class OurHeadersJob(SecurityHeadersJob):
    info = dict(SecurityHeadersJob.info, criticity="medium")
```

## Profile of the organization

`organization`, provided by `botscheduler`, holds the [profile set in the *Settings* section](organization.md), for telling what concerns it. All its attributes can be empty:

Attribute or method | Description
--- | ---
`name`, `aliases`, `domains`, `sectors`, `countries` | values of the profile ; all are lists, except the name. The sectors are values of STIX, the countries are codes
`owns(domain)` | whether a domain, or one of its parent domains, is in `domains`
`is_named(text)` | whether a text contains the name or an alias, as whole words
`in_sector(sector)`, `in_country(code)` | whether it is one of its sectors, as named by STIX, MISP or Ransomware.live, or one of its countries

```python
for domain in found:
    self.add_finding(domain, "critical" if organization.owns(domain) else None)
```

## Report objects

As mentioned before, report objects can be used to tune report's layout to be displayed for an execution in the WUI. The following screenshot shows where a report is generated and how it looks like.

<p align="center"><table><tbody><tr><td>
<img src="img/job-executions-list.png" alt="Job execution report from the list of executions">
</td><td>
<img src="img/job-execution-modal.png" alt="Job execution report shown in a modal">
</td></tr></tbody></table></p>

A report is an assembly of objects from [Tinyscript](https://github.com/dhondta/tinyscript)'s report feature. For a complete list of report objects and more, please refer to [this documentation](https://python-tinyscript.readthedocs.io/en/latest/reporting.html). The most relevant report object classes in this project are:

**Class** | **HTML tag** | **Description**
--- | --- | ---
`Code(c)` | `pre` | Code block, taking 1 argument: the [c]ode
`Data(d)` |  | Data [d]ictionary ; its HTML is generated using [json2html](https://pypi.org/project/json2html/)
`Image(s,d,w,h)` | `img` | Image reference, taking up to 4 arguments: the [s]ource and optionally a [d]escription, the [w]idth and the [h]eight
`List(*i)` | `ol`, `ul` | List of [i]tems that can be ordered or not
`Table(d,ch,rh,cf)` | `table` | Table with column and row headers, taking 3 arguments : a list of rows as the [d]ata, a list of [c]olumn [h]eaders, a list of [r]ow [h]eaders and a list of [c]olumn [f]ooters
`Text(c,t)` | `p` | Text paragraph, taking 1 argument : the [c]ontent to be displayed as a paragraph or any user-defined [t]ag
`Section(t)` | `h2` | Bold section title line, taking 1 argument : section title's [t]ext
`Subsection(t)` | `h3` | Bold section title line, taking 1 argument : subsection title's [t]ext

By convention, the available jobs use the `Section` object class for their report title. For instance, in the case of `haveibeenpwned.PwnedPasswordsJob`, the return list of the `run` method holding the report objects simply consist of:

```python
Section("Pwned passwords found on HaveIBeenPwned?")
List(*list_of_pwned_passwords)
```

!!! warning "Escape untrusted data"
    
    Except `Data`, report objects include their content in the HTML as is. Use `escape` (provided by `botscheduler`) on anything coming from a remote service or a user, e.g. `Code(escape(output))`.

!!! note "Report object nesting"
    
    Report objects can be nested, e.g. `Table([[img, Data(d)]])`.

Another interesting example is this of `shodan.ShodanHostsCheckJob`:

```python
Section("Hosts found on Shodan")
Data(hosts)
```

The robot getting the hosts formats them as a dictionary, suitable for use with the `Data` report object, hence the simplicity in its definition as here before.

## More examples

These modules can be put as is in a [folder of jobs](#overview), e.g. `myjobs`.

### Check several items at the same time

`check_each` runs a function on 10 items at a time. When it raises an `OSError` or a `ValueError`, the item is listed in *Could not be checked*. This job checks that some TCP ports are open and only sends a notification when one is closed. As the report also lists the open ones, `add_finding` tells which ones count for the [risk score](#criticity):

```python
"""A job to check that services are reachable."""
import socket
from botscheduler import *


def _connect(service):
    host, port = service.rsplit(":", 1)
    try:
        socket.create_connection((host, int(port)), 5).close()
    except (ConnectionRefusedError, TimeoutError):
        return "Closed"
    return "Open"


class ServicesJob(JobBase):
    info = {
        'job_class_name': "Services - Availability check",
        'criticity':      "high",
        'notes':          "This will connect to the services of the provided file, given as host:port.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of services'}],
    }

    @report
    def run(self, services_path, **kwargs):
        self._data, errors = check_each(_connect, read_entries(services_path))
        for service, state in self._data.items():
            if state == "Closed":
                self.add_finding(service, details="Closed")
        self._notify = "Closed" in self._data.values() or len(errors) > 0
        return findings("Services", self._data, errors)
```

### Use a bot with an API key

This job lists the wireless networks seen around a place, with the bot of a service whose arguments are a name and a token:

```python
"""A job to list the wireless networks of a city."""
from botscheduler import *
from pybots import WiGLEAPI


class CityNetworksJob(JobBase):
    info = {
        'job_class_name': "WiGLE - Open networks of a city",
        'criticity':      "info",
        'notes':          "This will list the wireless networks without encryption of a city.",
        'arguments':      [{'type': 'string', 'description': 'WiGLE API name'},
                           {'type': 'string', 'description': 'WiGLE API token'},
                           {'type': 'string', 'description': 'City'},
                           {'type': 'string', 'description': 'Country code', 'optional': True}],
    }

    @report
    def run(self, api_name, api_token, city, country="", **kwargs):
        with WiGLEAPI(api_name, api_token) as api:
            found = api.search(city=city, country=country or None, encryption="None")['results']
        self._data = [OrderedDict([("Name", n['ssid']), ("BSSID", n['netid']), ("Road", n.get('road'))]) for n in found]
        return findings("Open networks", self._data)
```

See [*The bots*](bots.md) for what each one can do.

### Apply a rule of your own

This job relies on `InternetDBBot` but only reports the ports that are not expected:

```python
"""A job to find unexpected open ports."""
from botscheduler import *
from pybots import InternetDBBot


class UnexpectedPortsJob(JobBase):
    info = {
        'job_class_name': "InternetDB - Unexpected open ports",
        'criticity':      "high",
        'notes':          "This will list the open ports of the provided hosts, except the allowed ones.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of IP addresses or networks'},
                           {'type': 'string', 'description': 'Allowed ports, e.g. 80,443'}],
    }

    @report
    def run(self, ips_path, allowed, **kwargs):
        allowed = {int(port) for port in allowed.split(",")}
        with InternetDBBot() as bot:
            hosts, errors = bot.hosts_from_list(*read_entries(ips_path)), bot.errors
        self._data = {}
        for ip, host in sort_hosts(hosts).items():
            ports = sorted(set(host['ports']) - allowed)
            if ports:
                self._data[ip] = ", ".join(map(str, ports))
        return findings("Unexpected open ports", self._data, errors)
```

### Only report what is new

A job can keep its last results in a file, here at the root of the project, and compare them with the new ones:

```python
"""A job to find the new hosts of domains."""
import json
from botscheduler import *
from pathlib import Path
from pybots import CertSpotterBot

STATE = Path("known-hosts.json")


class NewHostsJob(JobBase):
    info = {
        'job_class_name': "Cert Spotter - New hosts",
        'criticity':      "info",
        'notes':          "This will list the hosts that were not in the certificates at the previous execution.",
        'arguments':      [{'type': 'file', 'description': 'Path to the list of domain names'}],
    }

    @report
    def run(self, domains_path, **kwargs):
        with CertSpotterBot() as bot:
            found, errors = bot.names_from_list(*read_entries(domains_path)), bot.errors
        known = json.loads(STATE.read_text()) if STATE.exists() else {}
        self._data = {}
        for domain, names in found.items():
            new = sorted(set(names) - set(known.get(domain, [])))
            if new:
                self._data[domain] = new
        STATE.write_text(json.dumps(dict(known, **found)))
        return findings("New hosts", self._data, errors)
```

### Lay the report out

`findings` is not mandatory: any [report object](#report-objects) can be returned. This job needs no argument and shows the state of the server:

```python
"""A job to report the state of the server."""
import os
import shutil
from botscheduler import *


class ServerStateJob(JobBase):
    info = {'job_class_name': "Server - State", 'notes': "This will report the load and the free space."}

    @report
    def run(self, **kwargs):
        disk = shutil.disk_usage("/")
        used = 100 * disk.used // disk.total
        self._notify = used > 90
        return [
            Section("State of the server"),
            Text("The disk is almost full" if used > 90 else "Everything is fine"),
            Subsection("Details"),
            Table([["%d%%" % used, "%.2f" % os.getloadavg()[0]]], column_headers=["Disk used", "Load"]),
            Subsection("Biggest folders of the project"),
            List(*[escape(e.name) for e in os.scandir(".") if e.is_dir()][:5]),
        ]
```

### Test a job without the server

`run` can be called directly, from the root of the project:

```sh
$ .venv/bin/python
>>> import sys
>>> sys.path.insert(0, "src")
>>> from core import base
>>> sys.modules['botscheduler'] = base
>>> from myjobs.services import ServicesJob
>>> job = ServicesJob("job", "execution")
>>> print(job.run("data/services.txt"))
>>> job.risk_score, job.findings
(50, [{'title': 'mail.example.com:25', 'criticity': 'high', 'details': 'Closed'}])
```

This prints the HTML of the report, then its risk score and findings. No email is sent, as no profile is loaded.

## Robot classes

Defining a job class is one issue, writing robot classes in [PyBots](https://github.com/dhondta/python-pybots) is another. Of course, the `run` method can always contain machinery to perform complex network communication tasks, but [PyBots](https://github.com/dhondta/python-pybots) is aimed at standardizing the way robots are made and used through context managers. If you would like to get a new robot implemented for use in a Bots Scheduler job, please [submit an enhancement issue](https://github.com/dhondta/python-pybots/issues/new) or implement it yourself, preferably [sending a pull request](https://github.com/dhondta/python-pybots/pulls) for incrementing the library.

The way robots from [PyBots](https://github.com/dhondta/python-pybots) can be used is particularly convenient for sparing lines of code in job class definitions. For instance, this is the whole `run` method of `netlas.NetlasHostsCheckJob`:

```python
@report
def run(self, hosts_path, api_key="", **kwargs):
    with NetlasBot(api_key or None) as bot:
        self._data = bot.hosts_from_list(*read_entries(hosts_path))
        errors = bot.errors
    return findings("Hosts found on Netlas", sort_hosts(self._data), errors)
```

The whole work is done by the `NetlasBot` that exposes a very simple interface for getting its result. Setting `self._data` triggers the [email notifications](server.md#notifications) when it is not empty. Setting `self._notify` to `True` or `False` overrides this.

`botscheduler` also provides these functions:

- `read_entries(path)` returns the entries of a data file without its description, comments and empty lines.
- `check_each(function, items)` applies a function to multiple items at the same time. It returns the results and the errors by item, the latter to be given to `findings`.
- `sort_hosts(hosts)` sorts a dictionary by host: the IP addresses, then the names.
- `findings(title, data, errors)` makes the report items for the data, or *Nothing found* if it is empty. If some items could not be checked, e.g. because of a rate limit, it also lists these errors, so that the report does not look complete.

Another example is `shodan.ShodanHostsCheckJob` that calls `ShodanBot`, itself relying on `ShodanAPI` that implements the full API as of [this documentation](https://developer.shodan.io/api).

