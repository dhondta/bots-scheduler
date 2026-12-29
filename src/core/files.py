"""Request handler of the data files."""
import os
import string
from datetime import datetime, timezone
from tornado.web import HTTPError, removeslash

from . import settings
from .datastore import data_path
from .handlers import BaseHandler


# browsers only know the content type of .txt files ; the content is checked anyway
CONTENT_TYPES = ["application/octet-stream", "text/plain"]
EXTENSIONS    = [".dat", ".lst", ".raw", ".txt"]
# only the beginning of the bigger files, e.g. wordlists, is sent to the Web interface
MAX_CONTENT   = 1024 * 1024


class FilesHandler(BaseHandler):
    def _get_path(self, filename, exists=True):
        """Get the absolute path of a data file or raise the relevant HTTP error."""
        try:
            path = data_path(filename)
        except ValueError:
            raise HTTPError(400, reason='Bad data file path')
        if exists and not os.path.isfile(path):
            raise HTTPError(404)
        return path

    def _get_file(self, filename, path):
        """Gets the metadata and the content of a data file.

        It's a blocking operation.

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR
        :param str path:     absolute path to the data file
        """
        with open(path, 'rb') as f:
            content = f.read(MAX_CONTENT + 1)
        # a file copied to the folder while the server runs has no metadata yet
        return dict(self.datastore.get_datafile(filename) or {'filename': filename}, size=os.path.getsize(path),
                    content=content[:MAX_CONTENT].decode("utf-8", "replace"), truncated=len(content) > MAX_CONTENT)

    @removeslash
    async def get(self, filename=None):
        """Returns the list of available data files or the content of one of them.

        Handles two endpoints:
            GET /api/v1/files
            GET /api/v1/files/filename

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR (already URL-decoded by Tornado)
        """
        if filename is not None:
            return self.finish(await self._run(self._get_file, filename, self._get_path(filename)))
        self.finish({'files': await self._get_range(self.datastore.get_datafiles, datetime(1970, 1, 1, tzinfo=timezone.utc))})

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
        self.datastore.add_audit_log("main", "Data files", "file added", user=self.username,
                                     description="Added data file '{}'".format(filename))

    @removeslash
    async def post(self, filename=None):
        """Adds a data file.

        Handles an endpoint:
            POST /api/v1/files
        """
        if filename is not None:
            raise HTTPError(405)
        try:
            f = self.request.files['file'][0]
        except (KeyError, IndexError):
            raise HTTPError(400, reason='No file provided')
        # this mitigates directory traversal ; only paths relative to settings.DATA_BASE_DIR are allowed
        path = self._get_path(f.filename, False)
        filename = os.path.relpath(path, os.path.abspath(settings.DATA_BASE_DIR))
        if f.content_type not in CONTENT_TYPES:
            raise HTTPError(400, reason='Bad data file content type')
        if os.path.splitext(path)[1] not in EXTENSIONS:
            raise HTTPError(400, reason='Bad data file extension')
        if os.path.exists(path) or self.datastore.get_datafile(filename) is not None:
            raise HTTPError(400, reason='File exists')
        # filter content not in printable characters
        printable = string.printable.encode()
        for i, line in enumerate(f.body.splitlines()):
            if any(c not in printable for c in line):
                raise HTTPError(400, reason='Bad character at line %d' % (i + 1))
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
        self.datastore.add_audit_log("main", "Data files", "file deleted", user=self.username,
                                     description="Deleted data file '{}'".format(filename))

    @removeslash
    async def delete(self, filename):
        """Deletes a data file.

        Handles an endpoint:
            DELETE /api/v1/files/filename

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR (already URL-decoded by Tornado)
        """
        await self._run(self._delete_file, filename, self._get_path(filename))
        self.finish({'file': filename})

    @removeslash
    def options(self, filename):
        """Checks if a data file exists.

        Handles an endpoint:
            OPTIONS /api/v1/files/filename

        :param str filename: path to the data file, relative to settings.DATA_BASE_DIR (already URL-decoded by Tornado)
        """
        self._get_path(filename)
