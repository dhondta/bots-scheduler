# Server tuning

!!! note "This page is for system administrators"
    
    This page presents some options of the launcher script for tuning the parameters of the application components.
    
    If you want user-oriented information, please consult [the related page](jobs.md). For developer-oriented information, please consult [the other related page](howto.md).

!!! warning "Performance and tuning"
    
    This project uses components based on popular projects. This documentation is not aimed to compare the performance while tuning the component parameters. For more information about their tuning, please refer to the related documentations.

-----

## Overview

The application is architectured as follows:

<p align="center"><img src="img/botscheduler-internals.png" alt="Bots Scheduler's internals"></p>

- Scheduling: [APScheduler](https://apscheduler.readthedocs.io/en/stable/)
- Web server: [Tornado](https://www.tornadoweb.org/en/stable/)
- Web frontend: [Backbone.js](https://backbonejs.org/)
- Backend DB: SQLite, MySQL or PostgreSQL
- Reverse proxy: [mitmproxy](https://mitmproxy.org/)

Application's options are organized per component, as presented hereafter. You can see them by invoking `./bots-scheduler run --help`.

-----

## Server

The server can be run locally or not and its port is tunable. By default, the proxy listens on all the network interfaces. You can also tune the location where it searches for job classes. Note that this last parameter is a list, meaning that `--jobs` can be used multiple times to include multiple folders. These are given by name, not by path, and must be at the root of the project (see [*How to make a job*](howto.md#overview)).

Option | Description | Default
--- | --- | ---
`--debug` | run the server in debug mode ; the proxy then only listens on `127.0.0.1` | 
`-c`, `--no-venv-cache` | do not use the cache of Pip while setting up the virtual environment | 
`-j`, `--jobs` | folder with jobs to be imported, in addition to `src/jobs` | `jobs`
`-d`, `--data-dir` | folder with the data files to be used | `data`
`-l`, `--local` | run the server locally, **without the authentication proxy** ; it then only listens on `127.0.0.1`, on *port+1* | 
`-p`, `--port` | listening port of the proxy ; the scheduler listens on *port+1*, on `127.0.0.1` | `8888`

For instance, for trying the application without authentication, at `http://localhost:8889`:

```sh
$ ./bots-scheduler run --local
```

Some more examples:

```sh
$ ./bots-scheduler run --port 9443                        # other port, the scheduler then uses 9444
$ ./bots-scheduler run --jobs myjobs --data-dir /srv/data  # own jobs and another folder of data files
$ ./bots-scheduler run --timezone Europe/Brussels         # schedules in local time
```

## Organization

A profile of your organization puts the results of the jobs in context. It is set in `conf/organization.ini`, created at the first run. All the fields are optional ; those with several values are separated by commas:

Field | Description | Effect
--- | --- | ---
`name` | name of the organization | title of the [risk reports](jobs/risk.md#the-report) and subject of their emails ; your organization is recognized among the victims of ransomware
`aliases` | other names, brands or subsidiaries | same for the victims of ransomware
`domains` | domains, without `www` | your domains are recognized among the new breaches and the victims of ransomware, and left out of the lookalike domains
`sectors` | sectors of activity, see below | the victims of ransomware with the same sector are highlighted ; needed by the job [*New victims of your sector*](jobs/threats.md#ransomwarelive-new-victims-of-your-sector)
`countries` | codes of 2 letters | the victims of ransomware with the same sector **and** country get a higher criticity

For instance:

```ini
[organization]
name      = ACME
aliases   = ACME Hospitals, Acmesoft
domains   = example.com, example.org
sectors   = healthcare, technology
countries = BE, FR
```

Sector | Name on Ransomware.live
--- | ---
`agriculture` | Agriculture and Food Production
`education` | Education
`energy` | Energy & Utilities
`financial-services` | Financial Services
`government` | Government & Defense
`healthcare` | Healthcare
`hospitality` | Hospitality
`manufacturing` | Manufacturing
`professional-services` | Professional Services
`retail` | Retail & E-Commerce
`technology` | Technology
`transportation` | Transportation

Restart the server after a change. It does not start if a value is not valid, and tells which one. Another file can be given with `--organization`, e.g. for several servers.

!!! note "Privacy"
    
    The profile is only compared with the results on the server. It is never sent to the services queried by the jobs, but the reports and the emails show it to their readers.
    
    Choose names that are specific enough: a victim is considered as yours when its name contains one of them as whole words.

## Notifications

The scheduler can be tuned to send email notifications when a job finds something or fails, and periodic [risk reports](jobs/risk.md#the-report). You can tune this by specifying an SMTP configuration in the INI format and one or more SMTP profiles, as defined in the SMTP configuration. These profiles are the section titles of the INI configuration.

Option | Description | Default
--- | --- | ---
`--smtp-config` | SMTP INI configuration file | `conf/smtp.ini`
`--smtp-profile` | one or more SMTP profiles to be selected from the configuration file | 

!!! note "SMTP INI configuration fields"
    
    The format supports 7 fields, like shown in the example below.
    
        [my-profile]
        hostname = localhost
        port     = 25
        security = unencrypted
        user     = changeme
        password = changeme
        from     = changeme@mydomain.com
        to       = changeme@mydomain.com
    
    For the sake of simplicity, a template configuration is provided in the `conf` folder of the project.
    
    Note that, for the `security` field, using a default port sets it to the appropriate value such as in the following list. Setting this value is thus, in most cases, not required.
    
    - 25: `unencrypted`
    - 465: `ssl`
    - 587: `starttls`

For instance, with this section in `conf/smtp.ini`:

```ini
[security-team]
hostname = smtp.example.com
port     = 587
user     = scheduler@example.com
password = changeme
from     = scheduler@example.com
to       = security@example.com
```

this sends the reports to the security team:

```sh
$ ./bots-scheduler run --smtp-profile security-team
```

With several profiles, e.g. `--smtp-profile security-team managers`, each one gets the reports of all the jobs, including the risk reports. A profile sends to one address: use a mailing list for more people.

A report is sent when the job found something, and a short message when it failed (see [*Notifications*](jobs.md#notifications) for the details). To try it, run the job [*New breaches*](jobs/leaks.md#have-i-been-pwned-new-breaches) with 90 days: it needs no data file and always finds something. The job [*Risk report*](jobs/risk.md#the-report) sends an email in any case. If nothing is received, look for *Could not send email* in the output of the server.

## Backend database

3 different classical backends can be selected: SQLite, MySQL and PostgreSQL. The table names can all be tuned for a better flexibility into a production DBMS.

Option | Description | Default
--- | --- | ---
`--db-config` | database INI configuration file | `conf/db.ini`
`--db-profile` | profile to be selected from the configuration file | `sqlite`
`--executions-table` | executions table name | `scheduler_execution`
`--jobs-table` | jobs table name | `scheduler_jobs`
`--files-table` | data files table name | `scheduler_files`
`--logs-table` | logs table name | `scheduler_jobauditlog`
`--risks-table` | findings and risk scores table name | `scheduler_risks`

!!! note "Database INI configuration fields"
    
    A profile is a section of the INI configuration. Its name is the DBMS (`sqlite`, `mysql` or `postgresql`), otherwise the DBMS must be set with the field `dbms`.
    
        [sqlite]
        file_path = datastore.db
        
        [production]
        dbms     = postgresql
        user     = changeme
        password = changeme
        hostname = localhost
        port     = 5432
        database = scheduler
        sslmode  = disable
    
    The driver of MySQL or PostgreSQL is installed in the virtual environment when such a profile is selected.

For instance, for PostgreSQL:

```sh
$ sudo -u postgres createuser --pwprompt scheduler
$ sudo -u postgres createdb --owner scheduler scheduler
$ ./bots-scheduler run --db-profile production
```

The tables are created at the first run. The jobs are not copied from one database to another.

## Scheduler

The scheduler has multiple parameters that can be tuned as the timezone or coalescing missed job executions. It can limit concurrent executing instances of a same job and applies a grace time for job misfire for preventing the scheduler from being overwhelmed.

Option | Description | Default
--- | --- | ---
`--no-job-coalesce` | do not coalesce missed executions of a job | 
`--job-max-instances` | maximum number of concurrently executing instances of a job | `3`
`--job-misfire` | job misfire grace time in seconds | `3600`
`--threadpool-size` | threadpool size | `2`
`--timezone` | server's timezone | `UTC`

For instance, with many long jobs, this lets 5 of them run at the same time:

```sh
$ ./bots-scheduler run --threadpool-size 5 --timezone Europe/Brussels
```

A job that could not run at its time, e.g. because the server was stopped, still runs if it is less than one hour late. With `--job-misfire 86400`, this becomes one day. If several executions were missed, only one is done, unless `--no-job-coalesce` is used.

## Web server

The Web server has only one option, for tuning the number of threads that process the requests. Running a job from the WUI uses one of them until its end.

Option | Description | Default
--- | --- | ---
`--max-workers` | maximum number of workers | `8`

## Reverse proxy

The reverse authentication proxy is started as a separate process just before starting the scheduling server and stops right after this last one. It can be tuned with a certificate (then avoiding annoying warning messages or blocking due to an unregistered certificate) and a `.htpasswd` credentials file (beware to configure it with relevant permissions).

Option | Description | Default
--- | --- | ---
`--certificate` | TLS private certificate file | certificate of mitmproxy
`--htpasswd` | authentication file, with passwords hashed with bcrypt | `.htpasswd`

For instance, with a certificate of Let's Encrypt, whose private key and certificates must be in the same file:

```sh
$ sudo cat /etc/letsencrypt/live/example.com/{privkey,fullchain}.pem > scheduler.pem && chmod 600 scheduler.pem
$ ./bots-scheduler run --certificate scheduler.pem
```

If `.htpasswd` does not exist, it is created with the default credentials (`administrator:change-this`). See [*Installation*](install.md#credentials) for changing them.

!!! note "Public IP addresses"
    
    By default, mitmproxy refuses the connections coming from public IP addresses. This can be changed by setting `block_global: false` in `~/.mitmproxy/config.yaml`.
