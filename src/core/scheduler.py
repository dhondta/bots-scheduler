"""Scheduling, discovery and execution of the jobs."""
import json
import logging
import os
import socket
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.tornado import TornadoScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
from importlib import import_module
from pkgutil import iter_modules
from uuid import uuid4

from . import settings
from .base import JobBase, email_failure
from .datastore import RUN_JOB, Datastore, data_path


CRON_FIELDS = ["month", "day", "day_of_week", "hour", "minute"]

logger = logging.getLogger(__name__)


def import_class(path):
    """Import a class from its path, i.e. "package.module.Class"."""
    module, name = path.rsplit(".", 1)
    return getattr(import_module(module), name)


def get_available_jobs():
    """Get the information of the enabled job classes from the packages of settings.JOB_CLASS_PACKAGES. Only the leaves
    of the inheritance tree that have a name are considered, so that a job class can have parent classes."""
    jobs = {}
    for package_name in settings.JOB_CLASS_PACKAGES:
        try:
            package = import_module(package_name)
        except ImportError as e:
            logger.warning("Cannot import package '%s' (%s)", package_name, e)
            continue
        for module_info in iter_modules(package.__path__, package_name + "."):
            if module_info.ispkg:
                continue
            for obj in list(vars(import_module(module_info.name)).values()):
                if isinstance(obj, type) and issubclass(obj, JobBase) and len(obj.__subclasses__()) == 0:
                    info = obj.meta_info()
                    if info.get('enabled', True) and info.get('job_class_name', "New Job") != "New Job":
                        jobs[info['job_class_string']] = info
    return list(jobs.values())


def _notify_failure(job_id, error):
    job = Scheduler.instance.get_job(job_id)  # None if it was deleted in the meantime
    email_failure(job.name if job else job_id, error)


def run_job(job_class_string, job_id, *args, **kwargs):
    """Run a job and record its execution. This is called in a thread, either by APScheduler or for a custom run.

    :param str job_class_string: path to the job class
    :param str job_id:           job identifier
    :return:                     execution identifier, or None if the job class is disabled
    """
    datastore, execution_id, error = Scheduler.instance.datastore, uuid4().hex, None
    try:
        job_class = import_class(job_class_string)
        if not job_class.meta_info().get('enabled', True):
            return
    except Exception as e:  # reported hereafter, with the execution
        job_class, error = JobBase, e
    datastore.add_execution(execution_id, job_id, "scheduled", description=job_class.get_scheduled_description())
    try:
        if error:
            raise error
        # resolve arguments of type "file" ; a job can get more arguments than those described (i.e. the tokens of a
        #  single argument of type "list")
        args = list(args)
        for i, argument in enumerate(job_class.meta_info().get('arguments', [])[:len(args)]):
            if argument['type'] == "file":
                args[i] = data_path(args[i])
    except Exception as e:
        logger.exception(e)
        datastore.update_execution(execution_id, "scheduled error", result=JobBase.get_scheduled_error_result(),
                                   description=JobBase.get_scheduled_error_description())
        _notify_failure(job_id, e)
        return execution_id
    try:
        datastore.update_execution(execution_id, "running", hostname=socket.gethostname(), pid=os.getpid(),
                                   description=job_class.get_running_description())
        job = job_class(job_id, execution_id)
        result = job.run(*args, **kwargs)
        if job.findings is not None:
            datastore.add_risk(execution_id, job_id, job.risk_score, job.findings, job.unchecked)
        datastore.update_execution(execution_id, "succeeded", result=json.dumps(result, indent=4, sort_keys=True),
                                   description=job_class.get_succeeded_description(result))
    except Exception as e:
        logger.exception(e)
        datastore.update_execution(execution_id, "failed", result=job_class.get_failed_result(),
                                   description=job_class.get_failed_description())
        _notify_failure(job_id, e)
    return execution_id


class Scheduler(TornadoScheduler):
    """APScheduler with a SQL datastore and cron-style jobs made of a job class and its arguments. It must be created in
    the thread of the event loop, then its methods can be called from any thread."""
    instance = None

    def __init__(self):
        self.datastore = Datastore()
        super().__init__(
            jobstores={'default': self.datastore},
            executors={'default': ThreadPoolExecutor(settings.THREAD_POOL_SIZE)},
            job_defaults={'coalesce': settings.JOB_COALESCE, 'misfire_grace_time': settings.JOB_MISFIRE_GRACE_SEC,
                          'max_instances': settings.JOB_MAX_INSTANCES},
            logger=logger, timezone=settings.TIMEZONE)
        Scheduler.instance = self  # run_job only gets the arguments stored in the database

    def _trigger(self, cron):
        return CronTrigger(timezone=self.timezone, **cron)

    def create_job(self, name, job_class_string, pub_args, cron, **kwargs):
        """Add a job.

        :param str name:             job name
        :param str job_class_string: path to the job class
        :param list pub_args:        arguments of the job class
        :param dict cron:            values for CRON_FIELDS
        :param dict kwargs:          keyword arguments of the job class
        :return:                     job identifier
        :raises ValueError:          if the schedule is not valid
        """
        job_id = uuid4().hex
        self.add_job(RUN_JOB, self._trigger(cron), id=job_id, name=name, args=[job_class_string, job_id] + pub_args,
                     kwargs=kwargs)
        return job_id

    def edit_job(self, job, name, job_class_string, pub_args, cron):
        """Modify a job (see create_job), which stays paused if it was. If pub_args is None, these are not modified."""
        trigger = self._trigger(cron)
        self.modify_job(job.id, name=name, trigger=trigger,
                        args=[job_class_string, job.id] + (list(job.args[2:]) if pub_args is None else pub_args),
                        next_run_time=job.next_run_time and trigger.get_next_fire_time(None, datetime.now(self.timezone)))

    def get_enabled_jobs(self):
        """Get the jobs whose class is available."""
        enabled = {j['job_class_string'] for j in get_available_jobs()}
        return [j for j in self.get_jobs() if j.args[0] in enabled]
