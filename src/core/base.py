import configparser
import logging
import os
import socket
import struct
import sys
import traceback
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from html import escape
from http.client import HTTPException
from ipaddress import ip_address
from tinyscript.helpers import send_mail
from tinyscript.report import *
from tinyscript.report import __features__


__all__ = ["JobBase", "OrderedDict", "check_each", "escape", "findings", "ip2int", "read_entries", "report",
           "sort_hosts"] + __features__


DEFAULTS = {
    'job_class_string':  lambda c: "%s.%s" % (c.__module__, c.__name__),
    'job_class_name':    "New Job",
    'notes':             "",
    'arguments':         [],
    'example_arguments': "",
    'report_title':      None,
    'enabled':           True,
}
MAIL_CONFIG = None
MAIL_PROFILES = []


ip2int = lambda a: struct.unpack("!I", socket.inet_aton(a))[0]

logger = logging.getLogger(__name__)


def read_entries(path):
    """ Get the entries of a data file, without its description, comments and empty lines. """
    with open(path, encoding="utf-8", errors="replace") as f:
        return [l.strip() for l in f if l.strip() != "" and not l.startswith("#")]


def sort_hosts(hosts):
    """ Sort a dictionary by host, i.e. the IPv4 addresses, then the IPv6 ones, then the names. """
    def _key(item):
        try:
            ip = ip_address(item[0])
            return ip.version, int(ip), ""
        except ValueError:
            return 9, 0, item[0]
    return OrderedDict(sorted(hosts.items(), key=_key))


def check_each(function, items, workers=10):
    """ Apply a function to multiple items at the same time, continuing when it fails for some of them.

    :param function: function to be applied to each item ; a network error or a ValueError is recorded for its item
    :param items:    list of items
    :param workers:  number of items handled at the same time
    :return:         dictionary of the results by item, dictionary of the error messages by item
    """
    results, errors, items = OrderedDict(), OrderedDict(), list(OrderedDict.fromkeys(items))
    with ThreadPoolExecutor(workers) as executor:
        for item, future in [(i, executor.submit(function, i)) for i in items]:
            try:
                results[item] = future.result()
            except (HTTPException, OSError, ValueError) as e:
                errors[item] = str(e) or e.__class__.__name__
    return results, errors


def findings(title, data, errors=None):
    """ Make the report items for what was found, if any, then for what could not be checked.

    :param title:  title of the section
    :param data:   dictionary or list, displayed as a table
    :param errors: dictionary of the error messages by item, e.g. the attribute 'errors' of a bot
    """
    items = [Section(title)]
    if len(data) > 0:
        items.append(Data(data))
    else:
        items.append(Text("Nothing found"))
        # not given as an argument, see JobBase.get_failed_result
        items[-1]._style = {} if errors else {'color': "green"}
    if errors:
        items.extend([Section("Could not be checked"), Data(errors)])
    return items


def _load_mail_config(config, *profiles):
    """ SMTP configuration file load function. """
    global MAIL_CONFIG, MAIL_PROFILES
    MAIL_CONFIG = config
    MAIL_PROFILES = profiles


def email(profile, items):
    """ Function for sending a notification email. """
    c = MAIL_CONFIG
    if not c.has_section(profile):
        logger.error("No profile '%s'" % profile)
        return
    # mandatory parameters
    for option in ["from", "to", "hostname", "port"]:
        if not c.has_option(profile, option):
            logger.error("Missing option '%s'" % option)
            return
    kwargs = {}
    kwargs['server'] = (c.get(profile, "hostname"), int(c.get(profile, "port")))
    kwargs['content_type'] = "html"
    # optional SMTP parameters
    try:
        kwargs['security'] = c.get(profile, "security")
    except configparser.NoOptionError:
        pass
    try:
        kwargs['auth'] = (c.get(profile, "user", raw=True), c.get(profile, "password", raw=True))  # may contain "%"
    except configparser.NoOptionError:
        pass
    try:
        send_mail(c.get(profile, "from"), c.get(profile, "to"), items[0]._data, Report(*items[1:]).html(), **kwargs)
    except Exception as e:
        logger.error("Could not send email with profile '%s' (%s)" % (profile, str(e)))


def email_failure(name, error):
    """ Send a notification email for a job that failed. The traceback is only available in the report. """
    for profile in MAIL_PROFILES:
        try:
            email(profile, [Section("Failed job: " + " ".join(name.split())),  # a subject cannot have multiple lines
                            Section("Failed job: " + escape(name)),
                            Text(escape("%s: %s" % (error.__class__.__name__, error))),
                            Text("See the Reports section of the Web interface for the details.")])
        except Exception as e:  # e.g. bad port ; the execution is already recorded
            logger.error("Could not send email with profile '%s' (%s)" % (profile, str(e)))


def report(f):
    """ Method decorator for producing a report from a list of report items from tinyscript.report. """
    @wraps(f)
    def _wrapper(self, *args, **kwargs):
        items = f(self, *args, **kwargs)
        items = list(items) if isinstance(items, (tuple, list)) else [items]
        title = self.__class__.meta_info().get('report_title')
        if title:
            items.insert(0, Section(title))
        # trigger email notification based on an explicit flag or on non-empty data set as an attribute to the job
        if getattr(self, "_notify", len(getattr(self, "_data", [])) > 0):
            for profile in MAIL_PROFILES:
                email(profile, items)
        return Report(*items).html()
    return _wrapper


def _description(cls, *args):
    """ Default description of an execution. """
    return "hostname: %s | pid: %d" % (socket.gethostname(), os.getpid())


class JobBase:
    """ Base class of the jobs, defined with a class attribute 'info' (see DEFAULTS) and a method 'run', whose result is
         stored in JSON. The class methods can be redefined for customizing the description of the executions. """
    get_scheduled_description = get_scheduled_error_description = get_running_description = get_failed_description = \
        get_succeeded_description = classmethod(_description)
    
    def __init__(self, job_id, execution_id):
        self.job_id = job_id
        self.execution_id = execution_id
    
    def run(self, *args, **kwargs):
        raise NotImplementedError("Please implement this function")
    
    @classmethod
    def get_failed_result(cls):
        error = "".join(traceback.format_exception(*sys.exc_info()))
        title, code = Title("Unexpected Error"), Code(escape(error))
        # not given as arguments, as Tinyscript would then apply these styles to all the titles and codes afterwards
        title._style, code._style = {'color': "red"}, dict(code._style, size=11)
        return Report(title, code).html()
    
    @classmethod
    def get_scheduled_error_result(cls):
        return JobBase.get_failed_result()
    
    @classmethod
    def meta_info(cls):
        d = dict(getattr(cls, "info", {}))  # copied, as it can be inherited from a parent class
        for k, v in DEFAULTS.items():
            if k not in d.keys():
                d[k] = v(cls) if callable(v) else v
        return d

