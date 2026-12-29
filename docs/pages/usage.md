# Using the Web interface

This page shows how to schedule a first job, then presents each section of the interface. It is available at `https://localhost:8888` after the [installation](install.md).

<p align="center"><img src="img/ui_jobs.png" alt="List of the jobs"></p>

## A first job

This example checks every day whether the certificates of some servers are about to expire. It needs no account.

**1. Make the data file.** Create `servers.txt` on your computer:

```
# Our servers
www.example.com
mail.example.com:993
```

In the *Files* section, select it with *Choose File*, then click on *Add File*.

**2. Add the job.** In the *Jobs* section, click on *New Job* and fill in the form:

<p align="center"><img src="img/ui_add-job.png" alt="Form for adding a job"></p>

- *Name*: any name, e.g. `TLS certificates` ;
- *Class*: *Websites - TLS certificates check*. Type some letters for filtering the list. Its description and its arguments are then displayed ;
- *Arguments*: `servers.txt` and 30 days ;
- *Scheduling*: `30` as the minute and `9` as the hour, for every day at 9:30. More examples are in [*Schedules*](jobs.md#schedules).

!!! note "Timezone"
    
    The schedule is in the [timezone of the server](server.md#scheduler), displayed in the form and above the list. The column *Next Run* shows the actual time, both in the timezone of your browser and in UTC.

**3. Try it at once.** Click on *Custom Run* next to the job, then confirm.

**4. Read the report.** In the *Reports* section, click on the green icon at the end of the row. The gauge at the end of the report shows the [risk score](jobs/risk.md#risk-score):

<p align="center"><img src="img/ui_report.png" alt="Report of a job"></p>

**5. Get a summary by email.** Once you have some jobs, add another one with the class *Risk report - Score and findings of all the jobs*, 7 days, and `mon` as the day of the week: it gathers the findings of all the jobs every Monday (see [*Risk score and report*](jobs/risk.md#the-report)). The [emails must be set up](server.md#notifications) first.

## Jobs

The list shows the schedule and the next run of each job. Click on the name of a job for modifying, pausing, resuming or deleting it. A job that is paused keeps its settings and can still be run with *Custom Run*.

## Reports

<p align="center"><img src="img/ui_reports.png" alt="List of the executions"></p>

The executions of the last week are listed ; choose another time range on the left, then click on *Refresh*. Their state is one of these:

State | Meaning
--- | ---
`scheduled` | about to start
`running` | in progress
`succeeded` | done, the report can be read
`failed` | stopped by an error, displayed as the report
`scheduled error` | could not start, e.g. because its class or its data file does not exist anymore

The column *Risk* gives the [risk score](jobs/risk.md#risk-score) of the findings, from 0 to 100, with a bar of the color of the worst criticity. It is empty for the jobs that do not look for anything. For the overall score, add a job [*Risk report*](jobs/risk.md#the-report).

## Files

<p align="center"><img src="img/ui_files.png" alt="List of the data files"></p>

The data files are listed with their description and number of entries. Click on a row for displaying the content of the file:

<p align="center"><img src="img/ui_file-content.png" alt="Content of a data file"></p>

Only the first megabyte of a bigger file is displayed. For changing a file, delete it then add the new one with the same name: the jobs that use it do not have to be modified. See [*Data files*](jobs.md#data-files) for the format.

## Logs

<p align="center"><img src="img/ui_logs.png" alt="Audit logs"></p>

The audit logs tell who added, modified, paused, resumed, ran or deleted a job or a data file, or changed the settings, with the former and the new values.

## Settings

This section holds the [profile of your organization](organization.md): names, domains, sectors of activity and countries. It is used for highlighting what concerns you in the reports.
