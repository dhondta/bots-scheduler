"""A job to gather the findings of all the other jobs with an overall risk score."""
from botscheduler import *
from core.base import CRITICITIES, risk_bar, risk_gauge
from core.scheduler import Scheduler
from datetime import datetime, timedelta, timezone


MAX_FINDINGS = 500  # listed in the report


def _merge(risks, jobs):
    """ Merge the findings of multiple executions, the last one first. A finding seen several times is only kept once,
         as it was the last time. """
    merged = OrderedDict()
    for risk in risks:
        if risk['job_id'] in jobs:
            for finding in risk['findings']:
                merged.setdefault((risk['job_id'], finding['title']), dict(finding, last_seen=risk['created_time']))
    return merged


def _score(merged):
    return risk_score([f['criticity'] for f in merged.values()])


def _count(criticities):
    """ Count the findings by criticity, e.g. "2 critical, 1 low". """
    return ", ".join("%d %s" % (criticities.count(c), c) for c in reversed(CRITICITIES) if c in criticities) or "None"


def _table(rows):
    """ Make the table of the jobs ; Data would escape the HTML of the bars. """
    return Text("<table border='1'><thead><tr><th>Job</th><th colspan='2'>Risk score</th><th>Findings</th></tr></thead>"
                "<tbody>%s</tbody></table>" % "".join("<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td></tr>" % (
                    escape(name), score, risk_bar(score), count) for score, name, count in rows), tag="div")


class RiskReportJob(JobBase):
    info = {
        'job_class_name': "Risk report - Score and findings of all the jobs",
        'notes':          "This will compute an overall risk score from the findings of all the jobs during the last "
                          "days and list them, the most critical first. It is always sent by email, if notifications "
                          "are set up. The schedule sets its frequency ; the number of days should cover the time "
                          "between two executions: 1 for a daily report, 7 for a weekly one, 31 for a monthly one.",
        'criticity':      "info",
        'arguments':      [{'type': 'range', 'description': 'Number of days', 'min': 1, 'max': 366}],
    }

    @report
    def run(self, days, **kwargs):
        scheduler = Scheduler.instance
        datastore, period, end = scheduler.datastore, timedelta(days=days), datetime.now(timezone.utc)
        start, day = end - period, lambda t: t.astimezone(scheduler.timezone).strftime("%Y-%m-%d")
        jobs = {j.id: j.name for j in scheduler.get_enabled_jobs()}  # the deleted jobs are left out
        risks = [r for r in datastore.get_risks(start, end) if r['job_id'] in jobs]
        previous = [r for r in datastore.get_risks(start - period, start) if r['job_id'] in jobs]
        merged, by_job = _merge(risks, jobs), OrderedDict()
        score, levels = _score(merged), list(CRITICITIES)
        for risk in risks:
            by_job.setdefault(risk['job_id'], [])
        for (job_id, _), finding in merged.items():
            by_job[job_id].append(finding['criticity'])
        self._notify = True  # also without finding, so that a missing email means that there is a problem
        # the first item is the subject of the email
        summary = "Risk score: %d/100 (%s)" % (score, criticity(score))
        if organization.name:
            summary = "%s - %s" % (escape(organization.name), summary)
        items = [Section(summary), risk_gauge(score, suffix=", from %s to %s" % (day(start), day(end))),
                 Text("Findings: %s." % _count([f['criticity'] for f in merged.values()]).lower())]
        if previous:
            before = _score(_merge(previous, jobs))
            items.append(risk_gauge(before, "Score of the previous period"))
        if not risks:
            items.append(Text("No job looked for findings during this period."))
            items[-1]._style = {'color': "red"}  # not given as an argument, see JobBase.get_failed_result
        else:
            rows = [(risk_score(criticities), jobs[i], _count(criticities)) for i, criticities in by_job.items()]
            items.extend([Section("Risk by job"), _table(sorted(rows, key=lambda r: (-r[0], r[1])))])
        if merged:
            rows = sorted(merged.items(), key=lambda x: (-levels.index(x[1]['criticity']), jobs[x[0][0]], x[0][1]))
            items.extend([Section("Findings, the most critical first"), Data([OrderedDict([
                ('Criticity', f['criticity'].capitalize()), ('Job', jobs[job_id]), ('Finding', title),
                ('Details', f['details']), ('Last seen', day(datetime.fromisoformat(f['last_seen']))),
            ]) for (job_id, title), f in rows[:MAX_FINDINGS]])])
            if len(rows) > MAX_FINDINGS:
                items.append(Text("Other findings, not listed: %d ; see the reports of the jobs." %
                                  (len(rows) - MAX_FINDINGS)))
        incomplete = OrderedDict()
        for risk in reversed(risks):  # the last execution of each job prevails
            incomplete[risk['job_id']] = "entries not checked: %d" % risk['unchecked'] if risk['unchecked'] \
                                         else ""
        for job_id, state in datastore.get_last_states(start, end).items():
            if state != "succeeded" and job_id != self.job_id:
                incomplete[job_id] = "last execution failed"
        incomplete = sorted((jobs[i], problem) for i, problem in incomplete.items() if problem and i in jobs)
        if incomplete:
            items.extend([Section("Incomplete checks"), Text("The risk may be higher, as these jobs had problems."),
                          Data([OrderedDict([('Job', name), ('Problem', problem)]) for name, problem in incomplete])])
        return items
