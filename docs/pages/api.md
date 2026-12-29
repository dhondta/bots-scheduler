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
`GET` | `/files/{filename}` | get a data file, with its content
`POST` | `/files` | add a data file, sent as the field `file` of a form
`OPTIONS` | `/files/{filename}` | check that a data file exists
`DELETE` | `/files/{filename}` | delete a data file
`GET` | `/logs` | list the audit logs of a time range
`GET` | `/organization` | get the profile of the organization and the lists of values
`PUT` | `/organization` | replace the profile of the organization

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
$ curl --cacert ~/.mitmproxy/mitmproxy-ca-cert.pem -u my-username -H "Content-Type: application/json" https://localhost:8888/api/v1/jobs -d '{
    "name": "Check our passwords",
    "job_class_string": "jobs.haveibeenpwned.PwnedPasswordsJob",
    "pub_args": ["passwords.txt"],
    "hour": "6",
    "minute": "0"
  }'
{"job_id": "31fe2ff782fa480ab56b68fa742d211e"}
```

Such a body is given for each of the [available jobs](jobs.md). It can also be read from a file, with `-d @job.json`.

!!! note "Certificate"
    
    `--cacert` gives the authority that mitmproxy generates at its first run for the default certificate. From another machine, copy this file there. Leave this option out with your own certificate if it is trusted by the system (see [*Reverse proxy*](server.md#reverse-proxy)).

The following examples use this alias:

```sh
$ alias api='curl --cacert ~/.mitmproxy/mitmproxy-ca-cert.pem -u my-username'
$ URL=https://localhost:8888/api/v1
```

Get a job:

```sh
$ api $URL/jobs/31fe2ff782fa480ab56b68fa742d211e
{"month": "*", "day": "*", "week": "*", "day_of_week": "*", "hour": "6", "minute": "0", "job_id": "31fe2ff782fa480ab56b68fa742d211e", "name": "Check our passwords", "job_class_string": "jobs.haveibeenpwned.PwnedPasswordsJob", "pub_args": ["passwords.txt"], "next_run_time": "2026-12-30T06:00:00+00:00"}
```

Modify it, with all its fields ; the arguments stay the same if `pub_args` is left out:

```sh
$ api -X PUT -H "Content-Type: application/json" $URL/jobs/31fe2ff782fa480ab56b68fa742d211e -d '{
    "name": "Check our passwords",
    "job_class_string": "jobs.haveibeenpwned.PwnedPasswordsJob",
    "day_of_week": "mon",
    "hour": "7",
    "minute": "0"
  }'
```

Pause it, resume it, then delete it:

```sh
$ api -X PATCH $URL/jobs/31fe2ff782fa480ab56b68fa742d211e
$ api -X OPTIONS $URL/jobs/31fe2ff782fa480ab56b68fa742d211e
$ api -X DELETE $URL/jobs/31fe2ff782fa480ab56b68fa742d211e
```

## Executions

Run a job now ; the response comes at the end of the job:

```sh
$ api -X POST $URL/executions/31fe2ff782fa480ab56b68fa742d211e
{"execution_id": "1d75a894961143e2a3a9efae14d621f3"}
```

Then get its report. The field `result` holds the HTML of the report, itself encoded in JSON, hence it must be decoded twice, e.g. with [jq](https://jqlang.org/):

```sh
$ api -s $URL/executions/1d75a894961143e2a3a9efae14d621f3 | jq -r '.result | fromjson' > report.html
```

Field | Description
--- | ---
`state` | `scheduled`, `running`, `succeeded`, `failed` or `scheduled error`
`result` | report, encoded in JSON ; if the execution failed, HTML of the error, not encoded
`risk_score`, `criticity` | [risk score](jobs/risk.md#risk-score) from 0 to 100 and the matching level, or `null` if the job does not look for findings
`findings` | list of the findings, each with its `title`, `criticity` and `details`, or `null`
`scheduled_time`, `updated_time` | start and last change, in UTC
`hostname`, `pid`, `description` | where it ran
`job` | job, with its class in the field `task_name`

Get the score and the findings of an execution:

```sh
$ api -s $URL/executions/1d75a894961143e2a3a9efae14d621f3 | jq '{risk_score, criticity, findings}'
{
  "risk_score": 50,
  "criticity": "high",
  "findings": [
    {
      "title": "www.example.com",
      "criticity": "high",
      "details": "Expires soon (2027-01-10)"
    }
  ]
}
```

List the critical findings of the last 24 hours:

```sh
$ api -s $URL/executions | jq -r '.executions[] | .job.name as $job | .findings[]? | select(.criticity == "critical") | "\($job): \(.title)"'
Exploited vulnerabilities: CVE-2026-0001
```

## Time ranges

The executions and the logs are those of the last 24 hours by default, and all the data files are listed. Another range can be given in ISO 8601 format, in UTC if there is no timezone:

```sh
$ api "$URL/executions?time_range_start=2026-12-01T00:00:00&time_range_end=2026-12-31T23:59:59"
```

## Data files

```sh
$ api -F "file=@ips.txt" $URL/files
{"file": "ips.txt"}
$ api $URL/files
{"files": [{"filename": "ips.txt", "user": "my-username", "created_time": "2026-12-29T01:21:39.582532+00:00", "entries": 5, "description": "Public addresses of ACME"}]}
$ api $URL/files/ips.txt
{"filename": "ips.txt", "user": "my-username", "created_time": "2026-12-29T01:21:39.582532+00:00", "entries": 5, "description": "Public addresses of ACME", "size": 91, "content": "# Public addresses of ACME\n192.0.2.10\n...", "truncated": false}
$ api -X DELETE $URL/files/ips.txt
```

The size is in bytes. Only the first megabyte of a bigger file is returned, with `truncated` set to `true`. In the endpoints, the name of a file in a subfolder must be URL-encoded, e.g. `/files/customers%2Fips.txt`.

Only text files with printable ASCII characters and the extension `.dat`, `.lst`, `.raw` or `.txt` are accepted. The content type of the file must be `text/plain` ; `curl` sets it for `.txt` files, otherwise use `-F "file=@ips.lst;type=text/plain"`. An existing file is not replaced: delete it first.

## Logs

```sh
$ api $URL/logs
{"logs": [{"job_id": "31fe2ff782fa480ab56b68fa742d211e", "job_name": "Check our passwords", "event": "paused", "user": "my-username", "created_time": "2026-12-29T01:21:50.533580+00:00", "description": ""}]}
```

## Organization

`GET` returns the [profile](organization.md) in `organization` and the values allowed for the sectors and countries in `vocabularies`. `PUT` replaces the whole profile: the fields that are left out are emptied.

```sh
$ api -X PUT -H "Content-Type: application/json" $URL/organization -d '{
    "name": "ACME",
    "aliases": ["ACME Hospitals", "Acmesoft"],
    "domains": ["example.com", "example.org"],
    "sectors": ["healthcare", "technology"],
    "countries": ["BE", "FR"]
}'
```

When a value is not valid, nothing is saved and the field `error` of the response tells which one.

## Scripts

See [*Examples*](examples.md#scripts) for complete scripts in Python: adding many jobs, updating a data file, saving the reports, changing an API key, ...
