"""Request handlers of the Web interface and of the REST API."""
import json
from apscheduler.jobstores.base import JobLookupError
from datetime import timedelta, timezone
from dateutil.parser import parse
from html import escape
from tornado.ioloop import IOLoop
from tornado.web import HTTPError, RequestHandler, removeslash

from .base import organization
from .datastore import job_to_dict, now
from .organization import FIELDS, Organization
from .scheduler import CRON_FIELDS, get_available_jobs, run_job
from .vocabularies import COUNTRIES, SECTORS


__all__ = ["AuditLogsHandler", "BaseHandler", "ExecutionsHandler", "IndexHandler", "JobsHandler", "OrganizationHandler"]


def _diff(old, new, fields):
    """ Describe the differences for the audit logs, as HTML since the Web interface displays it as is. """
    return "".join('<b>%s</b>: <font color="red">%s</font> => <font color="green">%s</font><br>' %
                   (field, escape(str(old[field])), escape(str(new[field])))
                   for field in fields if old[field] != new[field])


class BaseHandler(RequestHandler):
    def prepare(self):
        self.scheduler = self.application.settings['scheduler']
        self.datastore = self.scheduler.datastore
        # username authenticated by the proxy (see core.proxy.ForwardUser)
        self.username = self.request.headers.get("X-Forwarded-User", "")

    async def _run(self, func, *args):
        """Run a blocking operation in a thread."""
        return await IOLoop.current().run_in_executor(self.application.settings['executor'], func, *args)

    def _get_time(self, name, default):
        """Get a time from the arguments of the request, in UTC if it has no timezone."""
        value = self.get_argument(name, None)
        if value is None:
            return default
        try:
            time = parse(value)
            return time.replace(tzinfo=timezone.utc) if time.tzinfo is None else time.astimezone(timezone.utc)
        except (OverflowError, ValueError):
            raise HTTPError(400, reason="Bad value for parameter: " + name)

    async def _get_range(self, func, start=None):
        """Get records in the time range given by the request, which is the last day by default."""
        end = now()
        return await self._run(func, self._get_time("time_range_start", start or end - timedelta(days=1)),
                               self._get_time("time_range_end", end))


class IndexHandler(BaseHandler):
    def get(self):
        self.render("index.html", jobs_meta_info=json.dumps(get_available_jobs()),
                    timezone=str(self.scheduler.timezone))


class JobsHandler(BaseHandler):
    def _build_job(self, job):
        next_run_time = job.next_run_time.isoformat() if job.next_run_time else ""
        return dict(job_to_dict(job), next_run_time=next_run_time)

    def _get_job(self, job_id):
        job = self.scheduler.get_job(job_id)
        if job is None:
            raise HTTPError(400, reason="Job not found")
        return job

    def _parse_body(self):
        """Get the name, class, arguments, schedule and other values from the body of the request."""
        try:
            body = json.loads(self.request.body)
        except ValueError:
            raise HTTPError(400, reason="Bad JSON data")
        if not isinstance(body, dict):
            raise HTTPError(400, reason="Bad JSON data")
        for field in ["name", "job_class_string"]:
            if field not in body:
                raise HTTPError(400, reason="Require this parameter: " + field)
            if not isinstance(body[field], str) or body[field] == "":
                raise HTTPError(400, reason="Bad value for parameter: " + field)
        if "." not in body['job_class_string']:
            raise HTTPError(400, reason="Bad value for parameter: job_class_string")
        cron = {field: body.pop(field) for field in CRON_FIELDS if field in body}
        if len(cron) == 0:
            raise HTTPError(400, reason="Require at least one of following parameters: " + ", ".join(CRON_FIELDS))
        args = body.pop('pub_args', None)
        if not (args is None or isinstance(args, list)):
            raise HTTPError(400, reason="Bad value for parameter: pub_args")
        return body.pop('name'), body.pop('job_class_string'), args, cron, body

    @removeslash
    async def get(self, job_id=None):
        """Get a job or all of them.

        GET /api/v1/jobs
        GET /api/v1/jobs/{job_id}
        """
        if job_id is None:
            jobs = await self._run(self.scheduler.get_enabled_jobs)
            return self.finish({'jobs': [self._build_job(job) for job in jobs]})
        job = await self._run(self.scheduler.get_job, job_id)
        if job is None:
            self.set_status(400)
            return self.finish({'error': "Job not found: %s" % job_id})
        self.finish(self._build_job(job))

    def _add_job(self, name, job_class_string, args, cron, kwargs):
        try:
            job_id = self.scheduler.create_job(name, job_class_string, args or [], cron, **kwargs)
        except (TypeError, ValueError):
            raise HTTPError(400, reason="Bad schedule or parameter")
        self.datastore.add_audit_log(job_id, name, "added", self.username)
        return job_id

    @removeslash
    async def post(self):
        """Add a job.

        POST /api/v1/jobs
        """
        job_id = await self._run(self._add_job, *self._parse_body())
        self.set_status(201)
        self.finish({'job_id': job_id})

    def _delete_job(self, job_id):
        job = self._build_job(self._get_job(job_id))
        self.scheduler.remove_job(job_id)
        self.datastore.add_audit_log(job_id, job['name'], "deleted", self.username, json.dumps(job))

    def _modify_job(self, job_id, name, job_class_string, args, cron, others):
        # NB: APScheduler would accept other parameters, including the function to be run
        if others:
            raise HTTPError(400, reason="Unknown parameter")
        job = self._get_job(job_id)
        old = self._build_job(job)
        try:
            self.scheduler.edit_job(job, name, job_class_string, args, cron)
        except (TypeError, ValueError):
            raise HTTPError(400, reason="Bad schedule or parameter")
        new = self._build_job(self._get_job(job_id))
        diff = _diff(old, new, ["name", "job_class_string", "pub_args", "minute", "hour", "day", "month", "day_of_week"])
        self.datastore.add_audit_log(job_id, name, "modified", self.username, diff)

    def _pause_job(self, job_id):
        name = self._get_job(job_id).name
        self.scheduler.pause_job(job_id)
        self.datastore.add_audit_log(job_id, name, "paused", self.username)

    def _resume_job(self, job_id):
        name = self._get_job(job_id).name
        self.scheduler.resume_job(job_id)
        self.datastore.add_audit_log(job_id, name, "resumed", self.username)

    async def _change(self, func, job_id, *args):
        try:
            await self._run(func, job_id, *args)
        except JobLookupError:  # deleted in the meantime
            raise HTTPError(400, reason="Job not found")
        self.finish({'job_id': job_id})

    @removeslash
    async def delete(self, job_id):
        """Delete a job.

        DELETE /api/v1/jobs/{job_id}
        """
        await self._change(self._delete_job, job_id)

    @removeslash
    async def put(self, job_id):
        """Modify a job.

        PUT /api/v1/jobs/{job_id}
        """
        await self._change(self._modify_job, job_id, *self._parse_body())

    @removeslash
    async def patch(self, job_id):
        """Pause a job.

        PATCH /api/v1/jobs/{job_id}
        """
        await self._change(self._pause_job, job_id)

    @removeslash
    async def options(self, job_id):
        """Resume a job.

        OPTIONS /api/v1/jobs/{job_id}
        """
        await self._change(self._resume_job, job_id)


class ExecutionsHandler(BaseHandler):
    @removeslash
    async def get(self, execution_id=None):
        """Get an execution or these of a time range.

        GET /api/v1/executions?time_range_start={ISO}&time_range_end={ISO}
        GET /api/v1/executions/{execution_id}
        """
        if execution_id is None:
            executions = await self._get_range(self._get_executions)
            return self.finish({'executions': executions})
        execution = await self._run(self.datastore.get_execution, execution_id)
        if execution is None:
            self.set_status(400)
            execution = {'error': "Execution not found: %s" % execution_id}
        self.finish(execution)

    def _get_executions(self, start, end):
        enabled = {j['job_class_string'] for j in get_available_jobs()}
        return [e for e in self.datastore.get_executions(start, end) if e.get('job', {}).get('task_name') in enabled]

    def _run_job(self, job_id):
        job = self.scheduler.get_job(job_id)
        if job is None:
            self.set_status(400)
            return {'error': "Job not found: %s" % job_id}
        execution_id = run_job(*job.args, **job.kwargs)
        self.datastore.add_audit_log(job_id, job.name, "custom_run", self.username, execution_id)
        return {'execution_id': execution_id}

    @removeslash
    async def post(self, job_id):
        """Run a job and wait for its end.

        POST /api/v1/executions/{job_id}
        """
        self.finish(await self._run(self._run_job, job_id))

    def delete(self, execution_id):
        raise HTTPError(501, reason="Not implemented yet.")


class AuditLogsHandler(BaseHandler):
    @removeslash
    async def get(self):
        """Get the audit logs of a time range.

        GET /api/v1/logs?time_range_start={ISO}&time_range_end={ISO}
        """
        self.finish({'logs': await self._get_range(self._get_logs)})

    def _get_logs(self, start, end):
        """Get the logs related to the data files and settings ("main"), to the enabled jobs and to the deleted jobs whose class is
        enabled."""
        classes = {j['job_class_string'] for j in get_available_jobs()}
        ids = {"main"} | {j.id for j in self.scheduler.get_enabled_jobs()}
        logs = []
        for log in self.datastore.get_audit_logs(start, end):
            enabled = log['job_id'] in ids
            if log['event'] == "deleted":
                try:
                    enabled = json.loads(log['description'])['job_class_string'] in classes
                except (KeyError, TypeError, ValueError):
                    pass
            if enabled:
                logs.append(log)
        return logs


class OrganizationHandler(BaseHandler):
    def _finish(self):
        self.finish({
            'organization': organization.to_dict(),
            'vocabularies': {
                'sectors': [dict(s._asdict(), value=value) for value, s in SECTORS.items()],
                'countries': [{'value': value, 'label': label} for value, label in COUNTRIES.items()],
            },
        })

    def get(self):
        """Get the profile of the organization and the values allowed for its fields.

        GET /api/v1/organization
        """
        self._finish()

    def _save(self, values):
        old, new = organization.to_dict(), Organization()
        new.load(values)  # validated first, so that the database always holds a valid profile
        new = new.to_dict()
        diff = _diff(old, new, FIELDS)
        if diff:
            self.datastore.set_setting("organization", new)
            organization.load(new)
            self.datastore.add_audit_log("main", "Organization", "settings modified", self.username, diff)

    async def put(self):
        """Replace the profile of the organization ; the missing fields are emptied.

        PUT /api/v1/organization
        """
        try:
            await self._run(self._save, json.loads(self.request.body))
        except ValueError as e:
            # not given as the reason of the response, as it holds a value of the user
            self.set_status(400)
            return self.finish({'error': "Bad JSON data" if isinstance(e, (UnicodeError, json.JSONDecodeError)) else str(e)})
        self._finish()
