"""Web server."""
import asyncio
import logging
import signal
from concurrent.futures import ThreadPoolExecutor
from tornado.web import Application

from . import settings
from .base import organization
from .files import FilesHandler
from .handlers import *
from .scheduler import Scheduler


API = "/api/v1/"

logger = logging.getLogger(__name__)


class Server:
    """Scheduler with its Web interface and REST API. It must be created in the thread of the event loop."""
    def __init__(self):
        self.scheduler = Scheduler()
        self.scheduler.datastore.reset_datafiles()
        try:
            organization.load(self.scheduler.datastore.get_setting("organization"))
        except ValueError as e:  # e.g. a value that was removed from a list
            logger.error("The profile of the organization is ignored, please save it again (%s)", e)
            organization.load()
        self.executor = ThreadPoolExecutor(settings.MAX_WORKERS)
        self.application = Application(
            [("/", IndexHandler)] +
            [(API + path + suffix, handler) for path, handler in [
                ("executions", ExecutionsHandler),
                ("files", FilesHandler),
                ("jobs", JobsHandler),
            ] for suffix in ["", "/(.*)"]] +
            [(API + "logs", AuditLogsHandler), (API + "organization", OrganizationHandler)],
            debug=settings.DEBUG,
            static_path=settings.STATIC_DIR_PATH,
            template_path=settings.STATIC_DIR_PATH,
            scheduler=self.scheduler,
            executor=self.executor,
        )

    def start(self):
        self.scheduler.start()

    async def stop(self):
        """Stop the scheduler, after the end of the running jobs."""
        self.scheduler.shutdown()
        await asyncio.sleep(0)  # the scheduler is shut down in a callback
        # wait for the custom runs without blocking the event loop, so that their responses can be sent
        await asyncio.get_running_loop().run_in_executor(None, self.executor.shutdown)


async def _run():
    server, stop, loop = Server(), asyncio.Event(), asyncio.get_running_loop()
    for s in [signal.SIGINT, signal.SIGTERM]:
        loop.add_signal_handler(s, stop.set)
    server.start()
    http_server = server.application.listen(settings.HTTP_PORT, settings.HTTP_ADDRESS)
    logger.info("Running server at %s:%d ...", settings.HTTP_ADDRESS, settings.HTTP_PORT)
    logger.info("*** You can access scheduler web ui at http://localhost:%d ***", settings.HTTP_PORT)
    await stop.wait()
    loop.remove_signal_handler(signal.SIGINT)  # a second Ctrl+C does not wait for the running jobs
    logger.info("Stopping scheduler ...")
    http_server.stop()
    await server.stop()
    logger.info("Done. Bye ~")


def run_server():
    """Run the server until it is interrupted. The settings must have been set with core.settings.configure."""
    asyncio.run(_run())
