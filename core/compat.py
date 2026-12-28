"""Compatibility layer for running NdScheduler 0.3.0 with maintained versions of its dependencies.

NdScheduler pins versions of 2015 (APScheduler 3.0, SQLAlchemy 1.0, Tornado 4.3), which do not run with the supported
versions of Python and conflict with these of mitmproxy. It is thus installed without its dependencies, and this module
restores what its handlers need from Tornado 4. It must be imported before any module of ndscheduler.server.

It also restores a function of Tinyscript 1 that PyBots 2.1.5 imports.
"""
import tinyscript.helpers
import tornado.gen
import tornado.web
from functools import wraps
from tornado.ioloop import IOLoop


def asynchronous(method):
    """Restore tornado.web.asynchronous (removed in Tornado 6): the request is only finished by calling finish()."""
    @wraps(method)
    def _wrapper(self, *args, **kwargs):
        self._auto_finish = False
        method(self, *args, **kwargs)
    return _wrapper


def engine(method):
    """Restore tornado.gen.engine (removed in Tornado 6) for the methods of a request handler: the coroutine runs in the
    background and its errors are handled as those of the request (without this, the client would wait forever)."""
    coroutine = tornado.gen.coroutine(method)

    @wraps(method)
    def _wrapper(self, *args, **kwargs):
        def _done(future):
            try:
                future.result()
            except Exception as e:
                self._handle_request_exception(e)
        IOLoop.current().add_future(coroutine(self, *args, **kwargs), _done)
    return _wrapper


if not hasattr(tornado.web, "asynchronous"):
    tornado.web.asynchronous = asynchronous
if not hasattr(tornado.gen, "engine"):
    tornado.gen.engine = engine
if not hasattr(tinyscript.helpers, "u"):
    tinyscript.helpers.u = tinyscript.helpers.ensure_str
