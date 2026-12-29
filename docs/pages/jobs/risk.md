# Risk score and report

Each job gives a criticity to what it finds. A risk score is computed from these findings at the end of each execution, and the job [*Risk report*](#risk-report-score-and-findings-of-all-the-jobs) sends an overall score with the list of the findings by email, as often as you want.

## Criticity

The level is defined by the job class. The page of each job gives it, as well as the interface when adding a job. For instance:

Criticity | Meaning | Example
--- | --- | ---
`critical` | act now | one of your hosts is linked to malware
`high` | act soon | the certificate of a server is not valid
`medium` | to be planned | a domain has no protection against email spoofing
`low` | to be improved | a website lacks security headers
`info` | inventory, not a risk | a subdomain was found

Some jobs set another level for each finding, e.g. according to the severity given by the service. See [*How to make a job*](../howto.md#criticity) for your own jobs, or for changing the level of a job.

## Risk score

The score goes from 0 to 100. The worst criticity sets the range, then the number of findings with this criticity raises the score in this range:

Worst criticity | 1 finding | 2 findings | 5 findings | Maximum
--- | --- | --- | --- | ---
`critical` | 75 | 88 | 95 | 100
`high` | 50 | 62 | 70 | 74
`medium` | 25 | 37 | 45 | 49
`low` | 1 | 13 | 20 | 24
`info`, or nothing found | 0 | 0 | 0 | 0

Hence, hundreds of minor findings never look like a critical one, and the score always tells how bad the worst finding is.

The score comes with a gauge, whose arrow points at the color of the worst criticity: gray (`info`), green (`low`), orange (`medium`), red (`high`) or dark red (`critical`).

<p align="center"><img src="../img/ui_gauges.png" alt="Gauges"></p>

It is displayed at the end of each report, in the column *Risk* of the section *Reports* (as a bar) and by the [REST API](../api.md#executions). It is empty for the jobs that do not look for anything, e.g. shell commands, when the execution failed and for the executions that precede this feature.

For instance, a job finds 2 high and 30 low problems: the worst criticity is `high`, hence the score is between 50 and 74. As there are 2 of them, it is 62. Once both are fixed, the 30 low ones remain and the score falls to 24.

!!! warning "What the score does not tell"
    
    - It only covers what your jobs check. Without a job about certificates, an expired one does not change it.
    - An entry that could not be checked, or a job that failed, does not raise it. The report lists them in *Incomplete checks*.

## Vulnerabilities

The criticity of a vulnerability depends on its actual risk:

Criticity | When
--- | ---
`critical` | known to be exploited
`high` | probability of exploitation of at least 10%, or critical severity (CVSS score of at least 9)
`medium` | high severity (at least 7), or unknown
`low` | other ones

Those of [*InternetDB*](hosts.md#internetdb-hosts-open-ports-and-vulnerabilities-check) are one level lower, as they are deduced from the versions of the software and may already be fixed.

## The report

### Risk report - Score and findings of all the jobs

It gathers the findings of all the jobs during the last days, whatever their frequency:

- the overall risk score, computed from all these findings, and the score of the previous period
- the score of each job, with a bar
- the list of the findings, the most critical first (500 at most)
- the incomplete checks, i.e. the jobs whose last execution failed or could not check some entries

<p align="center"><img src="../img/ui_risk.png" alt="Risk report"></p>

Argument | Type | Example
--- | --- | ---
Number of days | number, from 1 to 366 | `7`

**Frequency**: this is the schedule of the job. The number of days should cover the time between two executions:

Frequency | minute | hour | day | month | day of week | Number of days
--- | --- | --- | --- | --- | --- | ---
Daily, at 8:00 | `0` | `8` | `*` | `*` | `*` | `1`
Working days | `0` | `8` | `*` | `*` | `mon-fri` | `3`
Weekly, on Monday | `0` | `8` | `*` | `*` | `mon` | `7`
Every two weeks | `0` | `8` | `1,15` | `*` | `*` | `17`
Monthly, on the first day | `0` | `8` | `1` | `*` | `*` | `31`
Quarterly | `0` | `8` | `1` | `1,4,7,10` | `*` | `92`

Several of these jobs can be added, e.g. a daily and a monthly one.

**Criticity**: info ; its own executions have no score, as the findings are those of the other jobs.

**Notification**: at each execution, even without any finding. A missing email thus means that there is a problem. This requires an [SMTP profile](../server.md#notifications) ; otherwise, the report is only in the section *Reports*.

??? example "Add it with the REST API"
    
    ```json
    {
        "name": "Weekly risk report",
        "job_class_string": "jobs.risk.RiskReportJob",
        "pub_args": [7],
        "day_of_week": "mon",
        "hour": "8",
        "minute": "0"
    }
    ```

??? example "Sample report"
    
    **Risk score: 75/100 (critical)**
    
    Risk score: 75/100 (critical), from 2026-12-21 to 2026-12-28.
    
    Findings: 1 critical, 1 high, 1 low.
    
    Score of the previous period: 50/100 (high).
    
    **Risk by job**
    
    Job | Risk score | Findings
    --- | --- | ---
    Exploited vulnerabilities | 75 | 1 critical
    TLS certificates | 50 | 1 high
    Security headers | 1 | 1 low
    
    **Findings, the most critical first**
    
    Criticity | Job | Finding | Details | Last seen
    --- | --- | --- | --- | ---
    Critical | Exploited vulnerabilities | CVE-2026-0001 | Added: 2026-12-27, Vendor: ACME, Product: VPN | 2026-12-28
    High | TLS certificates | www.example.com | Expires soon (2027-01-10) | 2026-12-28
    Low | Security headers | www.example.org | no Content-Security-Policy | 2026-12-27
    
    **Incomplete checks**
    
    Job | Problem
    --- | ---
    Shodan hosts | last execution failed

The gauges are not shown in this sample.

**Good to know**:

- The subject of the email holds the score, e.g. *Risk score: 75/100 (critical)*: use it for sorting your emails.
- A finding seen by several executions of a job is only counted once, with its last criticity and details.
- A finding fixed during the period is still listed: the column *Last seen* tells when it was found for the last time.
- The findings of the deleted jobs are left out.
- The other emails do not change: each job still sends its own report when it finds something.
