# Shell commands

These jobs run any command on the scheduling server and put its output in the report. They need no data file and no account.

!!! danger "Not enabled by default"
    
    Any user of the Web interface could run any command with the rights of the server. These jobs are therefore **disabled**. For enabling one, set `'enabled'` to `True` in its `info` dictionary in `src/jobs/shell.py`, then restart the server. A [job of your own](../howto.md) that only runs one precise command is safer.

A command that fails, i.e. with an exit code other than 0, makes the execution fail. Its error output is not in the report. As for any failure, a [notification](../server.md#notifications) is sent. These jobs have no [risk score](risk.md#risk-score), as nothing tells what a problem is in their output.

### Shell Command

It runs a command given as a list: the program, then its arguments. No shell is involved, hence `*`, `|`, `>` or `$HOME` have no special meaning.

Argument | Type | Example
--- | --- | ---
Tokenized OS command | list in JSON | `["df", "-h", "/"]`

<p align="center"><img src="../img/job_shell-command.png" alt="Shell Command"></p>

??? example "Add it with the REST API"
    
    With a single argument of type list, the items of the list are the arguments:
    
    ```json
    {
        "name": "Free disk space",
        "job_class_string": "jobs.shell.ShellCommand",
        "pub_args": ["df", "-h", "/"],
        "hour": "*/6",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **df -h /**
    
    ```
    Filesystem      Size  Used Avail Use% Mounted on
    /dev/sda1        98G   41G   53G  44% /
    ```

More commands:

Command | Result
--- | ---
`["uptime"]` | load of the server
`["ss", "-tln"]` | listening ports
`["dig", "+short", "example.com", "MX"]` | mail servers of a domain
`["nmap", "-F", "192.0.2.10"]` | open ports, if Nmap is installed and if you are allowed to scan this host

### Raw Shell Command

It gives a whole line to the shell, hence pipes, redirections and variables work.

Argument | Type | Example
--- | --- | ---
OS command as a string | text | `ps aux --sort=-%mem \| head -n 5`

<p align="center"><img src="../img/job_raw-shell-command.png" alt="Raw Shell Command"></p>

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Biggest logs",
        "job_class_string": "jobs.shell.RawShellCommand",
        "pub_args": ["du -sh /var/log/* 2>/dev/null | sort -rh | head -n 10"],
        "day_of_week": "mon",
        "hour": "7",
        "minute": "0"
    }
    ```

More commands:

Command | Result
--- | ---
`grep -c 'Failed password' /var/log/auth.log` | number of failed SSH logins (fails if there is none)
`curl -sI https://example.com \| head -n 1` | status of a website
`df -P \| awk '$5+0 > 90'` | file systems filled at more than 90%
