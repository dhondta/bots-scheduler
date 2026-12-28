import dateutil.parser
import dateutil.tz
import os
import sqlalchemy
import string
import tornado.web
from datetime import datetime
from ndscheduler import constants, settings, utils
from ndscheduler.core.datastore import tables
from ndscheduler.core.datastore.providers import base
from ndscheduler.server.handlers.base import BaseHandler
from sqlalchemy import desc, select
from tornado.ioloop import IOLoop


# browsers only know the content type of .txt files ; the content is checked anyway
CONTENT_TYPES = ["application/octet-stream", "text/plain"]
EXTENSIONS    = [".dat", ".lst", ".raw", ".txt"]


tables.DATAFILES = sqlalchemy.Table(
    settings.FILES_TABLENAME, tables.METADATA,
    sqlalchemy.Column('filename', sqlalchemy.Text, nullable=False, primary_key=True),
    sqlalchemy.Column('user', sqlalchemy.Text, nullable=True),
    sqlalchemy.Column('created_time', sqlalchemy.DateTime(timezone=True), nullable=False,
                      default=utils.get_current_datetime),
    sqlalchemy.Column('entries', sqlalchemy.Integer, nullable=True),
    sqlalchemy.Column('description', sqlalchemy.Text, nullable=True))


def data_path(filename):
    """Get the absolute path of a data file, making sure that it is inside settings.DATA_BASE_DIR.

    :param str filename: path to the data file, relative to settings.DATA_BASE_DIR
    :raises ValueError:  if the path is outside settings.DATA_BASE_DIR
    """
    root = os.path.abspath(settings.DATA_BASE_DIR)
    path = os.path.abspath(os.path.join(root, filename))
    if not path.startswith(os.path.join(root, "")):
        raise ValueError("Bad data file path")
    return path


def get_file_metadata(filename):
    """Get the description and lines count of a data file."""
    c, d = 0, ""
    with open(filename, encoding="utf-8", errors="replace") as f:
        for i, l in enumerate(f):
            if i == 0 and l.startswith("#"):
                d = l[1:].strip()
            if len(l.strip()) > 0 and not l.startswith("#"):
                c += 1
    return d, c


class FilesHandler(BaseHandler):
    def _get_path(self, filename, exists=True):
        """Get the absolute path of a data file or raise the relevant HTTP error."""
        try:
            path = data_path(filename)
        except ValueError:
            raise tornado.web.HTTPError(400, reason='Bad data file path')
        if exists and not os.path.isfile(path):
            raise tornado.web.HTTPError(404)
        return path

    async def _run(self, func, *args):
        """Run a blocking operation on the thread executor."""
        return await IOLoop.current().run_in_executor(self.executor, func, *args)

    @tornado.web.removeslash
    async def get(self, filename=None):
        """Returns the list of available data files.

        Handles only one endpoint:
            GET /api/v1/files
        """
        if filename is not None:
            raise tornado.web.HTTPError(405)
        time_range_end = self.get_argument('time_range_end', utils.get_current_datetime().isoformat())
        time_range_start = self.get_argument('time_range_start', datetime(1970, 1, 1).isoformat())
        self.finish(await self._run(self.datastore.get_datafiles, time_range_start, time_range_end))

    def _add_file(self, filename, path, content):
        """Adds a data file.

        It's a blocking operation.

        :param str filename:  path to the data file, relative to settings.DATA_BASE_DIR
        :param str path:      absolute path to the data file
        :param bytes content: content of the data file
        """
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(content)
        self.datastore.add_datafile(filename, user=self.username)
        self.datastore.add_audit_log("main", "Data files", constants.AUDIT_LOG_FILE_ADDED, user=self.username,
                                     description="Added data file '{}'".format(filename))

    @tornado.web.removeslash
    async def post(self, filename=None):
        """Adds a data file.

        Handles an endpoint:
            POST /api/v1/files
        """
        if filename is not None:
            raise tornado.web.HTTPError(405)
        try:
            f = self.request.files['file'][0]
        except (KeyError, IndexError):
            raise tornado.web.HTTPError(400, reason='No file provided')
        # this mitigates directory traversal ; only paths relative to settings.DATA_BASE_DIR are allowed
        path = self._get_path(f.filename, False)
        filename = os.path.relpath(path, os.path.abspath(settings.DATA_BASE_DIR))
        if f.content_type not in CONTENT_TYPES:
            raise tornado.web.HTTPError(400, reason='Bad data file content type')
        if os.path.splitext(path)[1] not in EXTENSIONS:
            raise tornado.web.HTTPError(400, reason='Bad data file extension')
        if os.path.exists(path) or self.datastore.get_datafile(filename) is not None:
            raise tornado.web.HTTPError(400, reason='File exists')
        # filter content not in printable characters
        printable = string.printable.encode()
        for i, line in enumerate(f.body.splitlines()):
            if any(c not in printable for c in line):
                raise tornado.web.HTTPError(400, reason='Bad character at line %d' % (i + 1))
        await self._run(self._add_file, filename, path, f.body)
        self.set_status(201)
        self.finish({'file': filename})

    def _delete_file(self, filename, path):
        """Deletes a data file.

        It's a blocking operation.

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR
        :param str path:     absolute path to the data file
        """
        os.remove(path)
        self.datastore.remove_datafile(filename)
        self.datastore.add_audit_log("main", "Data files", constants.AUDIT_LOG_FILE_DELETED, user=self.username,
                                     description="Deleted data file '{}'".format(filename))

    @tornado.web.removeslash
    async def delete(self, filename):
        """Deletes a data file.

        Handles an endpoint:
            DELETE /api/v1/files/filename

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR (already URL-decoded by Tornado)
        """
        await self._run(self._delete_file, filename, self._get_path(filename))
        self.finish({'file': filename})

    @tornado.web.removeslash
    def options(self, filename):
        """Checks if a data file exists.

        Handles an endpoint:
            OPTIONS /api/v1/files/filename

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR (already URL-decoded by Tornado)
        """
        self._get_path(filename)


def __add_datafile(self, filename, description="", **kwargs):
    """Insert a data file.
    :param str filename:    string for the relative path to the data file.
    :param str description: string for describing the data file.
    """
    descr, entries = get_file_metadata(data_path(filename))
    description = description or descr
    datafile = {
        'filename': filename,
        'description': description,
        'entries': entries,
    }
    datafile.update(kwargs)
    data_insert = tables.DATAFILES.insert().values(**datafile)
    self.engine.execute(data_insert)
base.DatastoreBase.add_datafile = __add_datafile


def __build_datafile(self, row):
    """Return datafile from a row of scheduler_datafiles table.
    :param obj row: row instance of scheduler_datafiles table.
    :return:        dictionary of data file.
    :rtype:         dict
    """
    try:
        created_time = self.get_time_isoformat_from_db(row.created_time)
    except TypeError:  # the SQLite provider expects a string, but gets a datetime object when selecting from the table
        created_time = row.created_time.isoformat()
    return_dict = {
        'filename': row.filename,
        'user': row.user,
        'created_time': created_time,
        'entries': row.entries,
        'description': row.description}
    return return_dict
base.DatastoreBase._build_datafile = __build_datafile


def __get_datafile(self, filename):
    """Return a data file dictionary.

    :param str filename: name of the data file.
    :return:             data file
    :rtype:              dict
    """
    select_file = tables.DATAFILES.select().where(tables.DATAFILES.c.filename == filename)
    rows = self.engine.execute(select_file)
    for row in rows:
        return self._build_datafile(row)
base.DatastoreBase.get_datafile = __get_datafile


def __get_datafiles(self, time_range_start, time_range_end):
    """Return a list of data files.

    :param str time_range_start: ISO format for time range starting point.
    :param str time_range_end:   ISO for time range ending point.
    :return:                     dictionary with all data files within the given timeframe sorted by created_time
    :rtype:                      dict
    """
    utc = dateutil.tz.gettz('UTC')
    start_time = dateutil.parser.parse(time_range_start).replace(tzinfo=utc)
    end_time = dateutil.parser.parse(time_range_end).replace(tzinfo=utc)
    selectable = select('*').where(tables.DATAFILES.c.created_time.between(start_time, end_time)) \
                            .order_by(desc(tables.DATAFILES.c.created_time))
    rows = self.engine.execute(selectable)
    return {'files': [self._build_datafile(row) for row in rows]}
base.DatastoreBase.get_datafiles = __get_datafiles


def __remove_datafile(self, filename):
    """Remove a data file.
    :param str filename: string for the relative path to the data file.
    """
    data_delete = tables.DATAFILES.delete().where(tables.DATAFILES.c.filename == filename)
    self.engine.execute(data_delete)
base.DatastoreBase.remove_datafile = __remove_datafile


def __reset_datafiles(self):
    """Reset the table of data files according to the base directory."""
    for row in self.engine.execute(tables.DATAFILES.select()):
        if not os.path.isfile(data_path(row.filename)):
            data_delete = tables.DATAFILES.delete().where(tables.DATAFILES.c.filename == row.filename)
            self.engine.execute(data_delete)
    for root, _, files in os.walk(settings.DATA_BASE_DIR):
        for f in files:
            f = os.path.relpath(os.path.join(root, f), settings.DATA_BASE_DIR)
            select_file = tables.DATAFILES.select().where(tables.DATAFILES.c.filename == f)
            if len(list(self.engine.execute(select_file))) == 0:
                self.add_datafile(f)
base.DatastoreBase._reset_datafiles = __reset_datafiles

