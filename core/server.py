import os
import signal
import tornado.web
from ndscheduler import default_settings, settings
from ndscheduler.server import handlers, server

from . import patches
from .files import FilesHandler


class StaticFileHandler(tornado.web.StaticFileHandler):
    """ Serve the static files of this project and, for these that it does not redefine, the ones of NdScheduler. """
    fallback = os.path.abspath(default_settings.STATIC_DIR_PATH)

    @classmethod
    def get_absolute_path(cls, root, path):
        abspath = super().get_absolute_path(root, path)
        return abspath if os.path.exists(abspath) else super().get_absolute_path(cls.fallback, path)

    def validate_absolute_path(self, root, absolute_path):
        if absolute_path.startswith(os.path.join(self.fallback, "")):
            root = self.fallback
        return super().validate_absolute_path(root, absolute_path)


class BotsSchedulerServer(server.SchedulerServer):
    VERSION = 'v1'
    singleton = None

    def __init__(self, scheduler_instance):
        # Start scheduler
        self.scheduler_manager = scheduler_instance
        scheduler_instance.get_datastore()._reset_datafiles()
        self.tornado_settings = {
            'debug': settings.DEBUG,
            'static_path': settings.STATIC_DIR_PATH,
            'static_handler_class': StaticFileHandler,
            'template_path': settings.TEMPLATE_DIR_PATH,
            'scheduler_manager': self.scheduler_manager,
        }
        # Setup server
        URLS = [
            # Index page
            (r'/', handlers.index.Handler),
            # APIs
            (r'/api/%s/files' % self.VERSION, FilesHandler),
            (r'/api/%s/files/(.*)' % self.VERSION, FilesHandler),
            (r'/api/%s/executions' % self.VERSION, handlers.executions.Handler),
            (r'/api/%s/executions/(.*)' % self.VERSION, handlers.executions.Handler),
            (r'/api/%s/jobs' % self.VERSION, handlers.jobs.Handler),
            (r'/api/%s/jobs/(.*)' % self.VERSION, handlers.jobs.Handler),
            (r'/api/%s/logs' % self.VERSION, handlers.audit_logs.Handler),
        ]
        self.application = tornado.web.Application(URLS, **self.tornado_settings)


def run_server():
    """ This function starts a scheduling server. The settings must have been set with core.config.configure. """
    # NdScheduler only handles SIGINT ; also stop properly when terminated (e.g. by a service manager)
    signal.signal(signal.SIGTERM, BotsSchedulerServer.signal_handler)
    BotsSchedulerServer.run()
