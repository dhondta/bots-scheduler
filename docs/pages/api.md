# REST API

The Web interface relies on a REST API, which can also be used by scripts. Its base URL is `https://localhost:8888/api/v1`, with the same [credentials](install.md#credentials) as the Web interface. The bodies of the requests and the responses are in JSON, except for sending a data file.

Method | Endpoint | Description
--- | --- | ---
`GET` | `/jobs` | list the jobs
`GET` | `/jobs/{job_id}` | get a job
`POST` | `/jobs` | add a job ; returns its `job_id`
`PUT` | `/jobs/{job_id}` | modify a job
`DELETE` | `/jobs/{job_id}` | delete a job
`PATCH` | `/jobs/{job_id}` | pause a job
`OPTIONS` | `/jobs/{job_id}` | resume a job
`GET` | `/executions` | list the executions of a time range
`GET` | `/executions/{execution_id}` | get an execution, with its report in the field `result`
`POST` | `/executions/{job_id}` | run a job now, wait for its end and return its `execution_id`
`GET` | `/files` | list the data files
`POST` | `/files` | add a data file, sent as the field `file` of a form
`OPTIONS` | `/files/{filename}` | check that a data file exists
`DELETE` | `/files/{filename}` | delete a data file
`GET` | `/logs` | list the audit logs of a time range

When a request is not valid, the response has the status code 400 with the reason, e.g. `400 Bad schedule or parameter`.

## Jobs

The body for adding or modifying a job has the following fields:

Field | Description
--- | ---
`name` | name of the job (required)
`job_class_string` | job class, with its folder and module, e.g. `jobs.shodan.ShodanHostsCheckJob` (required)
`pub_args` | list of the arguments, in the order of the [job class](howto.md#arguments) ; the last ones can be left out if they are optional
`month`, `day`, `day_of_week`, `hour`, `minute` | schedule, with at least one of these fields, in the [format of APScheduler](https://apscheduler.readthedocs.io/en/3.x/modules/triggers/cron.html#expression-types)

For instance, this adds a job that runs every day at 6:00, in the timezone of the server:

```sh
$ curl -k -u my-username -H "Content-Type: application/json" https://localhost:8888/api/v1/jobs -d '{
    "name": "Check our passwords",
    "job_class_string": "jobs.haveibeenpwned.PwnedPasswordsJob",
    "pub_args": ["passwords.txt"],
    "hour": "6",
    "minute": "0"
  }'
```

!!! note "Certificate"
    
    `-k` disables the verification of the certificate, needed with the default one of mitmproxy. Do not use it with your own certificate (see [*Reverse proxy*](server.md#reverse-proxy)).

## Time ranges

The executions and the logs are those of the last 24 hours by default, and all the data files are listed. Another range can be given in ISO 8601 format, in UTC if there is no timezone:

```sh
$ curl -k -u my-username "https://localhost:8888/api/v1/executions?time_range_start=2026-12-01T00:00:00&time_range_end=2026-12-31T23:59:59"
```

## Data files

```sh
$ curl -k -u my-username -F "file=@ips.txt" https://localhost:8888/api/v1/files
```

Only text files with printable ASCII characters and the extension `.dat`, `.lst`, `.raw` or `.txt` are accepted. An existing file is not replaced: delete it first.
