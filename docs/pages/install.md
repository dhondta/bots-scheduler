# Installation

Bots Scheduler runs on Linux and needs Python 3.10 or later, with Git and Pip.

```sh
$ git clone https://github.com/dhondta/bots-scheduler.git
$ cd bots-scheduler
$ pip install -r requirements.txt
$ ./bots-scheduler run
```

This only installs [Tinyscript](https://github.com/dhondta/tinyscript), needed by the launcher. At the first run, the launcher:

- creates `conf/db.ini` and `conf/smtp.ini` from their templates, if they do not exist;
- creates the virtual environment `.venv` and installs the packages of `requirements-server.txt` in it (this is done again only when the requirements change);
- creates `.htpasswd` with the default credentials, if it does not exist.

The Web interface is then available at `https://localhost:8888`. See [*Server tuning*](server.md) for the options.

## Credentials

!!! danger "Change the default credentials"
    
    The default credentials (`administrator:change-this`) are public. Change them before exposing the server.

The authentication file has one line per user, with the password hashed with bcrypt. It can be managed with `htpasswd` (package `apache2-utils` on Debian and Ubuntu):

```sh
$ htpasswd -cB .htpasswd my-username
```

!!! note "Python 3.10 and 3.11"
    
    Recent versions of mitmproxy require Python 3.12. With an older version of Python, mitmproxy 11.0.2 is installed, which does not get security fixes anymore and does not support passwords containing `:`. Python 3.12 or later is thus recommended for exposing the server.

## Upgrading

Get the new version with `git pull`, then run the launcher as usual: it updates the virtual environment.

!!! warning "From version 1.3 or older"
    
    - The code is now in the `src` folder. If you changed a file, e.g. `jobs/shell.py` for enabling the shell commands, `git pull` may refuse to overwrite it: save your change with `git stash` before pulling, then restore it with `git stash pop`. Your own modules in the `jobs` folder can stay there, they are still loaded.
    - The jobs stored in the database are updated when the server starts, as they referred to NdScheduler. The original ones are first copied to the table `scheduler_jobs_backup`. **An older version would delete the updated jobs**: see below before going back to it.
    - Custom jobs that import `ndscheduler` must use `from botscheduler import *` instead (see [*How to make a job*](howto.md)).
    - The jobs relying on Censys, HaveIBeenSold and NuclearLeaks are disabled, as these services are not available anymore (see [*Available jobs*](jobs.md)). Those already scheduled do not run and are hidden, with their executions.
    - Scripts that use the REST API now get an error 400, with the reason, when a job cannot be modified, deleted, paused or resumed. The older versions could answer 200 in this case.

For going back to version 1.3 or older, stop the server, restore the original jobs in the database, then get the older version:

```sql
DELETE FROM scheduler_jobs;
INSERT INTO scheduler_jobs SELECT * FROM scheduler_jobs_backup;
```

The jobs are then as they were before the upgrade: those added since are lost, those deleted since are back.

## Maintenance

- `./bots-scheduler clean` removes the SQLite database and **all the data files**.
- `./bots-scheduler reset` does the same and also removes the virtual environment. The files of the `conf` folder are kept.
