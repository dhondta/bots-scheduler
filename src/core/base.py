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
from html import escape, unescape
from http.client import HTTPException
from ipaddress import ip_address
from tinyscript.helpers import send_mail
from tinyscript.report import *
from tinyscript.report import __features__

from .organization import Organization


__all__ = ["JobBase", "OrderedDict", "check_each", "criticity", "escape", "findings", "ip2int", "organization",
           "read_entries", "report", "risk_score", "sort_hosts"] + __features__


# levels of criticity, with the range of the risk scores for each of them
CRITICITIES = OrderedDict([("info", (0, 0)), ("low", (1, 24)), ("medium", (25, 49)), ("high", (50, 74)),
                           ("critical", (75, 100))])
COLORS = {'info': "gray", 'low': "green", 'medium': "orange", 'high': "red", 'critical': "darkred"}


DEFAULTS = {
    'job_class_string':  lambda c: "%s.%s" % (c.__module__, c.__name__),
    'job_class_name':    "New Job",
    'notes':             "",
    'arguments':         [],
    'example_arguments': "",
    'report_title':      None,
    'criticity':         "medium",
    'enabled':           True,
}
# profile of the organization, set by the server from the database
organization = Organization()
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


def risk_score(criticities):
    """ Compute a risk score from 0 to 100. The worst criticity sets the range (see CRITICITIES), then the number of
         findings with this criticity sets the position in the range. Many minor findings are thus never presented as a
         major one.

    :param criticities: list of the criticities of the findings
    """
    if len(criticities) == 0:
        return 0
    worst = max(criticities, key=list(CRITICITIES).index)
    lowest, highest = CRITICITIES[worst]
    return highest - (highest - lowest) // criticities.count(worst)


def criticity(score):
    """ Get the criticity that corresponds to a risk score. """
    return next(c for c, (_, highest) in CRITICITIES.items() if score <= highest)


def _cells(*cells):
    """ Make a table with a single row of colored cells. The gauges are made of tables with inline styles, as most of the
         email clients do not display SVG images and ignore style sheets.

    :param cells: tuples with a width in pixels, a color (or None) and a content
    """
    style = "border:0;padding:0;height:10px;line-height:10px;font-size:10px;text-align:center;width:%dpx"
    return "<table cellspacing='0' cellpadding='0' border='0' style='border:0;border-collapse:collapse;width:%dpx'>" \
           "<tr>%s</tr></table>" % (sum(c[0] for c in cells), "".join("<td width='%d'%s style='%s'>%s</td>" % (
               width, " bgcolor='%s'" % color if color else "", (style + (";background-color:" + color if color else ""))
               % width, content or "&nbsp;") for width, color, content in cells if width > 0))


def risk_gauge(score, label="Risk score", suffix=""):
    """ Make a report item with a risk score and a gauge, where an arrow points at the color of its criticity. """
    level, widths = criticity(score), {c: 72 if c != "info" else 12 for c in CRITICITIES}
    lowest, highest = CRITICITIES[level]
    position = sum(widths[c] for c in list(CRITICITIES)[:list(CRITICITIES).index(level)])
    position += int(widths[level] * (score - lowest + .5) / (highest - lowest + 1))
    return Text("%s: <b>%d/100</b> (%s)%s" % (label, score, level, suffix) +
                _cells((position - 6, None, ""), (12, None, "&#9660;")) +
                _cells(*((width, COLORS[c], "") for c, width in widths.items())), tag="div")


def risk_bar(score):
    """ Make a small bar filled according to a risk score, with the color of its criticity. """
    filled = max(score, 4)  # still visible when the score is 0
    return _cells((filled, COLORS[criticity(score)], ""), (100 - filled, "lightgray", ""))


def _nested(value):
    return isinstance(value, dict) or isinstance(value, (list, tuple)) and any(isinstance(v, dict) for v in value)


def _describe(row):
    """ Describe the columns of a row, without the empty ones. """
    values = [(k, ", ".join(map(str, v)) if isinstance(v, (list, tuple)) else v) for k, v in row.items()]
    return ", ".join("%s: %s" % (k, v) for k, v in values if v not in [None, ""])


def _itemize(data, path=()):
    """ List the findings contained in the data of a report, as tuples with a title and its details. The title holds the
         keys leading to a row, plus its first value when it comes from a list. """
    if isinstance(data, dict) and (len(path) == 0 or any(map(_nested, data.values()))):
        for key, value in data.items():
            yield from _itemize(value, path + (str(key), ))
    elif isinstance(data, dict):
        yield " - ".join(path), _describe(data)
    elif isinstance(data, (list, tuple, set)):
        for value in data:
            if isinstance(value, dict):
                name = next((k for k, v in value.items() if v not in [None, ""]), None)
                if name is not None:
                    row = OrderedDict((k, v) for k, v in value.items() if k != name)
                    yield " - ".join(path + (str(value[name]), )), _describe(row)
            else:
                yield " - ".join(path + (str(value), )), ""
    else:
        yield " - ".join(path), "" if data is None else str(data)


class _Items(list):
    """ Report items that remember what they were made of. """
    data, errors = None, {}


def findings(title, data, errors=None):
    """ Make the report items for what was found, if any, then for what could not be checked.

    :param title:  title of the section
    :param data:   dictionary or list, displayed as a table
    :param errors: dictionary of the error messages by item, e.g. the attribute 'errors' of a bot
    """
    items = _Items([Section(title)])
    items.data, items.errors = data, errors or {}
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
        send_mail(c.get(profile, "from"), c.get(profile, "to"), unescape(items[0]._data), Report(*items[1:]).html(),
                  **kwargs)
    except Exception as e:
        logger.error("Could not send email with profile '%s' (%s)" % (profile, str(e)))


def email_failure(name, error):
    """ Send a notification email for a job that failed. The traceback is only available in the report. """
    for profile in MAIL_PROFILES:
        try:
            email(profile, [Section(escape("Failed job: " + " ".join(name.split()))),  # subject, on a single line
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
        self._evaluate(items)
        items = list(items) if isinstance(items, (tuple, list)) else [items]
        title = self.__class__.meta_info().get('report_title')
        if title:
            items.insert(0, Section(title))
        if self.findings is not None:
            items.append(risk_gauge(self.risk_score))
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
    
    # set at the end of the execution ; None if the job does not look for findings, e.g. a shell command
    findings = risk_score = None
    unchecked = 0
    _findings = None
    
    def add_finding(self, title, criticity=None, details=""):
        """ Add a finding to the risk score, instead of those deduced from the data of the report.

        :param title:     what was found and where ; a finding seen by multiple executions keeps the same title
        :param criticity: one of CRITICITIES (default: criticity of the job class)
        :param details:   additional information
        """
        criticity = criticity or self.__class__.meta_info()['criticity']
        if criticity not in CRITICITIES:
            raise ValueError("Bad criticity '%s', should be one of: %s" % (criticity, ", ".join(CRITICITIES)))
        if self._findings is None:
            self._findings = OrderedDict()
        known = self._findings.get(title)
        if known is None or risk_score([criticity]) > risk_score([known['criticity']]):
            details = str(details)
            self._findings[title] = {'title': title, 'criticity': criticity,
                                     'details': details[:297] + "..." if len(details) > 300 else details}
    
    def _evaluate(self, items):
        """ List the findings and compute the risk score. """
        data = items.data if isinstance(items, _Items) else None  # NB: the report objects also have an attribute 'data'
        if data is None:
            data = getattr(self, "_data", None)
        if self._findings is None and data is not None:
            self._findings = OrderedDict()
            if getattr(self, "_notify", True):  # otherwise, the job tells that there is no problem
                for title, details in _itemize(data):
                    self.add_finding(title, details=details)
        if self._findings is not None:
            self.findings = list(self._findings.values())
            self.risk_score = risk_score([f['criticity'] for f in self.findings])
        self.unchecked = len(items.errors) if isinstance(items, _Items) else 0
    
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

