# Examples

This page gives complete examples: which jobs to schedule for a given need, and scripts for managing them.

The commands and scripts use the [REST API](api.md) with the user `my-username`. They verify the certificate with the one of the authority that mitmproxy generates at its first run, `~/.mitmproxy/mitmproxy-ca-cert.pem`. Leave this option out if you use a certificate trusted by the system.

## Sets of jobs

The schedules use the timezone of the server. The names of the data files are those of the examples given for each job.

### Start without any account

These jobs are free and need no key. They already give a good overview of an organization:

Job | Data file | Schedule | Why
--- | --- | --- | ---
[TLS certificates](jobs/websites.md#websites-tls-certificates-check) | `servers.txt`, 15 days | `30 9 * * *` | renew them in time
[Expiration of the domains](jobs/domains.md#domains-expiration-check) | `domains.txt`, 30 days | `0 9 * * *` | do not lose them
[New certificates](jobs/domains.md#cert-spotter-new-certificates-check) | `domains.txt`, 1 day | `0 8 * * *` | detect the unexpected ones
[Newly exploited vulnerabilities](jobs/vulnerabilities.md#vulnerabilities-newly-exploited-in-products) | `products.txt`, 1 day | `30 7 * * *` | patch at once
[Email spoofing protection](jobs/domains.md#domains-email-spoofing-protection-check) | `domains.txt` | `15 9 * * mon` | block the emails sent in your name
[Lookalike domains](jobs/domains.md#lookalike-domains-registered-domains-check) | `domains.txt` | `0 2 * * sun` | prepare for phishing
[Risk report](jobs/risk.md#the-report) | 7 days | `0 10 * * mon` | get the score and the findings of all these jobs by email

The [script below](#add-many-jobs-at-once) adds them all.

### Watch the exposure of a network

1. List the hosts that you know in `ips.txt` and your domains in `domains.txt`.
2. Find the other ones once a month: [Cert Spotter](jobs/domains.md#cert-spotter-hosts-enumeration-from-certificates), [LeakIX](jobs/hosts.md#leakix-subdomains-enumeration), [DNSDB](jobs/domains.md#dnsdb-names-pointing-to-addresses). Add the new ones to the lists.
3. Check the open ports once a week: [InternetDB](jobs/hosts.md#internetdb-hosts-open-ports-and-vulnerabilities-check) or [Shodan](jobs/hosts.md#shodan-hosts-and-open-services-check).
4. Check the leaks every day: [LeakIX](jobs/hosts.md#leakix-domains-exposed-services-and-leaks-check).
5. Check every week that your addresses do not attack others: [GreyNoise](jobs/threats.md#greynoise-hosts-scanning-the-internet-check) and [abuse.ch](jobs/threats.md#abusech-hosts-linked-to-malware-check).

### Protect the accounts

Job | Schedule | What to do with the result
--- | --- | ---
[Breached accounts](jobs/leaks.md#have-i-been-pwned-breached-accounts-check) | `0 1 * * sat` | ask the owners to change their password
[New leaks and pastes](jobs/leaks.md#intelligence-x-new-leaks-and-pastes-check) | `45 8 * * *` | open the document and look for what was leaked
[Pwned passwords](jobs/leaks.md#have-i-been-pwned-pwned-passwords-check) | `30 10 1 * *` | replace them
[Public email addresses](jobs/leaks.md#hunter-public-email-addresses-of-domains) | `0 11 1 * *` | warn these people about phishing

### Detect phishing and imitations

- [Lookalike domains](jobs/domains.md#lookalike-domains-registered-domains-check) finds the similar names.
- [New certificates](jobs/domains.md#cert-spotter-new-certificates-check) finds the certificates for your own names.
- [PublicWWW](jobs/websites.md#publicwww-websites-with-a-given-source-code) finds the copies of your website.
- [WiGLE](jobs/websites.md#wigle-wi-fi-networks-with-given-names) finds the wireless networks that use your names.

### Follow the suppliers

Put their names in `suppliers.txt`, then schedule [recent victims](jobs/threats.md#ransomwarelive-recent-victims-check) every 8 hours. Before signing with a new one, run [all victims](jobs/threats.md#ransomwarelive-all-victims-search) and [breached domains](jobs/leaks.md#have-i-been-pwned-breached-domains-check) once with *Custom Run*.

### Report the risk

Several [risk reports](jobs/risk.md#the-report) can be scheduled, each one with its own frequency:

For | Schedule | Number of days | Why
--- | --- | --- | ---
the technical team | `0 8 * * mon-fri` | 3 | fix the new findings ; 3 days so that Monday covers the weekend
a weekly meeting | `0 10 * * mon` | 7 | choose what to fix first
the management | `0 8 1 * *` | 31 | compare the score with the previous month

Schedule them after the jobs that they gather, so that they hold their last results. Each selected [SMTP profile](server.md#notifications) gets all of them: use the rules of your mailbox, e.g. on the subject *Risk score*, for forwarding some to other people.

### Follow the attacks in your sector

1. Set your sectors and countries in the [profile of your organization](server.md#organization), then restart the server.
2. Schedule [*New victims of your sector*](jobs/threats.md#ransomwarelive-new-victims-of-your-sector) every day, with 1 day.
3. When a group comes back several times, look for its usual ways in and check that you are protected against them.

## Scripts

These Python scripts need [Requests](https://requests.readthedocs.io/) (`pip install requests`) and share this module, saved as `scheduler.py`:

```python
"""Connection to the REST API of Bots Scheduler."""
import os
import requests

URL = os.environ.get("SCHEDULER_URL", "https://localhost:8888/api/v1/")
session = requests.Session()
session.auth = (os.environ.get("SCHEDULER_USER", "my-username"), os.environ["SCHEDULER_PASSWORD"])
session.verify = os.path.expanduser("~/.mitmproxy/mitmproxy-ca-cert.pem")
session.trust_env = False  # otherwise, a file ~/.netrc or a proxy of the system could be used


def call(method, path, **kwargs):
    """Send a request and get its result, or an exception with the reason of the refusal."""
    r = session.request(method, URL + path, **kwargs)
    if not r.ok:
        raise SystemExit("%s %s: %s %s" % (method, path, r.status_code, r.reason))
    return r.json() if r.content else None
```

Give the password in the environment rather than in the scripts:

```sh
$ read -rs SCHEDULER_PASSWORD && export SCHEDULER_PASSWORD
$ python add_jobs.py
```

### Add many jobs at once

`add_jobs.py` adds the jobs of the [first set](#start-without-any-account), with the usual syntax of Cron. It can be run again: the jobs whose name already exists are left as they are.

```python
from scheduler import call

JOBS = [
    ("TLS certificates", "jobs.websites.CertificatesJob", ["servers.txt", 15], "30 9 * * *"),
    ("Domains expiration", "jobs.domains.DomainExpirationJob", ["domains.txt", 30], "0 9 * * *"),
    ("New certificates", "jobs.certspotter.CertSpotterCertificatesJob", ["domains.txt", 1], "0 8 * * *"),
    ("Exploited vulnerabilities", "jobs.vulnerabilities.NewExploitedVulnerabilitiesJob", ["products.txt", 1],
     "30 7 * * *"),
    ("Email spoofing", "jobs.domains.EmailProtectionJob", ["domains.txt"], "15 9 * * mon"),
    ("Lookalike domains", "jobs.lookalike.LookalikeDomainsJob", ["domains.txt"], "0 2 * * sun"),
    ("Weekly risk report", "jobs.risk.RiskReportJob", [7], "0 10 * * mon"),
]

existing = {job['name'] for job in call("GET", "jobs")['jobs']}
for name, job_class, arguments, cron in JOBS:
    if name in existing:
        print(name, "already exists")
        continue
    schedule = dict(zip(["minute", "hour", "day", "month", "day_of_week"], cron.split()))
    job = call("POST", "jobs", json=dict(name=name, job_class_string=job_class, pub_args=arguments, **schedule))
    print(name, "added with the identifier", job['job_id'])
```

!!! warning "Days of the week"
    
    Contrary to Cron, `0` is Monday and `6` is Sunday. Use the names (`mon`, `tue`, ...) to avoid mistakes.

### Update a data file

A data file must be deleted before being replaced. The jobs that use it are not affected if none runs in the meantime. For instance, `update_file.py` sends the list of the packages installed on a machine:

```python
import subprocess
import sys
from scheduler import call

NAME = "packages.txt"
packages = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True).stdout

if any(f['filename'] == NAME for f in call("GET", "files")['files']):
    call("DELETE", "files/" + NAME)
call("POST", "files", files={'file': (NAME, "# Packages of this machine\n" + packages, "text/plain")})
print("sent", len(packages.splitlines()), "packages")
```

Combined with the job [*Open source packages check*](jobs/vulnerabilities.md#vulnerabilities-open-source-packages-check), this warns you when a vulnerability is found in what you use.

### Run a job and save its report

The report is in HTML, encoded in JSON in the field `result`. `run_job.py` runs a job given by its name:

```python
import json
import sys
from scheduler import call

name = sys.argv[1]
job = next((job for job in call("GET", "jobs")['jobs'] if job['name'] == name), None)
if job is None:
    sys.exit("No job named '%s'" % name)
execution = call("GET", "executions/" + call("POST", "executions/" + job['job_id'])['execution_id'])
if execution['state'] == "succeeded":
    with open("report.html", "w", encoding="utf-8") as f:
        f.write(json.loads(execution['result']))
print(name, execution['state'])
```

```sh
$ python run_job.py "Email spoofing"
Email spoofing succeeded
```

### Save all the reports of the last week

```python
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from scheduler import call

start = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
folder = Path("reports")
folder.mkdir(exist_ok=True)
for execution in call("GET", "executions", params={'time_range_start': start})['executions']:
    if execution['state'] == "succeeded":
        name = re.sub(r"\W+", "-", execution['job']['name'] + "-" + execution['scheduled_time'][:16])
        (folder / (name + ".html")).write_text(json.loads(execution['result']), encoding="utf-8")
print(len(list(folder.iterdir())), "reports")
```

### Export the findings

`export_findings.py` writes the findings of the last week in a CSV file, e.g. for a spreadsheet or a ticketing tool. A finding seen several times is only written once, as it was the last time:

```python
import csv
from datetime import datetime, timedelta, timezone
from scheduler import call

FIELDS = ["criticity", "job", "title", "details", "last_seen"]

start = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
found = {}
for execution in call("GET", "executions", params={'time_range_start': start})['executions']:  # the last one first
    for finding in execution['findings'] or []:
        found.setdefault((execution['job']['job_id'], finding['title']),
                         dict(finding, job=execution['job']['name'], last_seen=execution['updated_time'][:10]))
with open("findings.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, FIELDS)
    writer.writeheader()
    writer.writerows(found.values())
print(len(found), "findings")
```

### Watch the risk with a monitoring tool

`check_risk.py` follows the convention of the [plugins of Nagios](https://nagios-plugins.org/doc/guidelines.html), that many tools support: its exit code is 0 when all is fine, 1 for a warning and 2 for a critical state. It takes the last score of each job during the last 7 days:

```python
import sys
from datetime import datetime, timedelta, timezone
from scheduler import call

start = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
scores = {}
for execution in call("GET", "executions", params={'time_range_start': start})['executions']:  # the last one first
    if execution['risk_score'] is not None:
        scores.setdefault(execution['job']['name'], execution['risk_score'])
if not scores:
    print("UNKNOWN - no score")
    sys.exit(3)
name, score = max(scores.items(), key=lambda x: x[1])
state = 2 if score >= 75 else 1 if score >= 50 else 0
print("%s - %s: %d/100 | risk=%d;50;75;0;100" % (["OK", "WARNING", "CRITICAL"][state], name, score, score))
sys.exit(state)
```

```sh
$ python check_risk.py ; echo $?
WARNING - TLS certificates: 50/100 | risk=50;50;75;0;100
1
```

### List the jobs that fail

The server sends an [email](jobs.md#notifications) each time that a job fails, if a profile is selected. Without it, `failures.py` lists the failures of the last 24 hours. It only prints something when there is a problem, hence it can also be run by a monitoring tool or by Cron:

```python
from scheduler import call

for execution in call("GET", "executions")['executions']:
    if execution['state'] in ["failed", "scheduled error"]:
        print(execution['scheduled_time'][:16], execution['job']['name'], execution['state'])
```

### Change an API key everywhere

`change_key.py` replaces an argument in all the jobs that use it:

```python
import getpass
from scheduler import call

FIELDS = ["name", "job_class_string", "minute", "hour", "day", "month", "day_of_week"]

old, new = getpass.getpass("Old key: "), getpass.getpass("New key: ")
for job in call("GET", "jobs")['jobs']:
    if old in job['pub_args']:
        arguments = [new if argument == old else argument for argument in job['pub_args']]
        call("PUT", "jobs/" + job['job_id'], json=dict({field: job[field] for field in FIELDS}, pub_args=arguments))
        print("Changed", job['name'])
```

The audit logs keep the former and the new arguments.

### Pause everything

E.g. during a maintenance. Use `OPTIONS` instead of `PATCH` for resuming the jobs:

```python
from scheduler import call

for job in call("GET", "jobs")['jobs']:
    call("PATCH", "jobs/" + job['job_id'])
    print("Paused", job['name'])
```
