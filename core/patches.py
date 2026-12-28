"""Modifications to the code of NdScheduler."""
from ndscheduler import constants, utils
from ndscheduler.core.scheduler_manager import SchedulerManager
from ndscheduler.core.scheduler.base import SingletonScheduler
from ndscheduler.server.handlers import audit_logs, base, executions
from tinyscript import code


def replace(func, old, new):
    """Replace a part of the code of a function, making sure that this part exists."""
    if old not in code.source(func):
        raise RuntimeError("Could not patch %s.%s" % (func.__module__, func.__qualname__))
    code.replace(func, old, new)


# additional audit events
constants.AUDIT_LOG_FILE_ADDED = 6
constants.AUDIT_LOG_DICT[constants.AUDIT_LOG_FILE_ADDED] = "file added"
constants.AUDIT_LOG_FILE_DELETED = 7
constants.AUDIT_LOG_DICT[constants.AUDIT_LOG_FILE_DELETED] = "file deleted"


# this modification gets the username authenticated by the proxy (see core.proxy.ForwardUser) for the audit logs
base.BaseHandler.get_username = lambda self: self.request.headers.get("X-Forwarded-User", "")

# this modification prevents disabled jobs from being triggered by the scheduler
replace(SingletonScheduler.run_job, "datastore = utils.get_datastore_instance()", """
    datastore = utils.get_datastore_instance()
    try:
        if not utils.import_from_path(job_class_path).meta_info()['enabled']: return
    except Exception: pass  # handled hereafter, while running the job""")

# this modification allows to define proxy job classes without catching these as valid templates in the WUI
replace(utils.get_all_available_jobs, "if issubclass(module_property, job.JobBase):",
        "if issubclass(module_property, job.JobBase) and len(module_property.__subclasses__()) == 0 and "
        "type(module_property) != job.JobBase and module_property.meta_info().get('enabled', True)"
        " and module_property.meta_info().get('job_class_name', 'New Job') != 'New Job':")

# this modification leverages the modification on utils.get_all_available_jobs to filter jobs at the scheduler level
replace(SchedulerManager.get_jobs, "return self.sched.get_jobs()", """
    enabled_jobs = [j['job_class_string'] for j in utils.get_all_available_jobs()]
    return [j for j in self.sched.get_jobs() if utils.get_job_name(j) in enabled_jobs]""")

# this modification leverages the modification on utils.get_all_available_jobs to filter executions
replace(executions.Handler._get_executions, "return executions", """
    jobs = [j['job_class_string'] for j in utils.get_all_available_jobs()]
    return {'executions': [e for e in executions['executions'] if e.get('job', {}).get('task_name') in jobs]}
    """)

# this modification leverages the modification on utils.get_all_available_jobs to filter audit logs ; the events related
#  to data files have "main" as their job identifier
replace(audit_logs.Handler._get_logs, "logs = self.datastore.get_audit_logs(time_range_start, time_range_end)", """
    import json
    from ndscheduler import utils
    enabled_job_ids = ["main"] + [j.id for j in self.scheduler_manager.get_jobs()]
    enabled_jobs = [j['job_class_string'] for j in utils.get_all_available_jobs()]
    logs_list = []
    for log in self.datastore.get_audit_logs(time_range_start, time_range_end)['logs']:
        try:
            if json.loads(log['description'])['job_class_string'] in enabled_jobs:
                logs_list.append(log)
        except (KeyError, TypeError, ValueError):
            if log['job_id'] in enabled_job_ids:
                logs_list.append(log)
    logs = {'logs': logs_list}""")

# this modification resolves arguments of type "file" (relative to settings.DATA_BASE_DIR) just before running a job ;
#  a job can get more arguments than those described (i.e. the tokens of a single argument of type "list")
replace(SingletonScheduler.run_scheduler_job, "job_class.run_job(job_id, execution_id, *args, **kwargs)", """
    from core.files import data_path
    newargs = list(args)
    for i, a in enumerate(job_class.meta_info()['arguments'][:len(newargs)]):
        if a['type'] == "file":
            newargs[i] = data_path(newargs[i])
    job_class.run_job(job_id, execution_id, *newargs, **kwargs)
    """)

# this modification adapts the default time ranges for API requests of executions and logs
for handler in [executions.Handler._get_executions, audit_logs.Handler._get_logs]:
    replace(handler, "ten_minutes_ago = now - timedelta(minutes=10)", "ten_minutes_ago = now - timedelta(days=1)")
