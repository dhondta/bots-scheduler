"""Tests for the authentication proxy, started as a separate process in front of a dummy server."""
import bcrypt
import os
import pytest
import socket
import ssl
import stat
import time
from argparse import Namespace
from base64 import b64encode
from core.proxy import create_htpasswd, run_proxy
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


class EchoUser(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(repr((self.headers.get("X-Forwarded-User"), self.headers.get("Authorization"))).encode())

    def log_message(self, *args):
        pass


def free_ports():
    """Find a free port followed by another free one."""
    for port in range(20000, 30000, 7):
        with socket.socket() as s1, socket.socket() as s2:
            try:
                s1.bind(("127.0.0.1", port))
                s2.bind(("127.0.0.1", port + 1))
                return port
            except OSError:
                continue


@pytest.fixture(scope="module")
def proxy(tmp_path_factory):
    cwd, port = os.getcwd(), free_ports()
    os.chdir(tmp_path_factory.mktemp("proxy"))
    server = HTTPServer(("127.0.0.1", port + 1), EchoUser)
    Thread(target=server.serve_forever, daemon=True).start()
    p = run_proxy(Namespace(debug=True, port=port, htpasswd=None, certificate=None,
                            default_users=["admin:password", "bob:secret"]))
    for _ in range(150):
        try:
            socket.create_connection(("127.0.0.1", port), 1).close()
            break
        except OSError:
            time.sleep(.1)
    yield port
    p.terminate()
    p.join(5)
    server.shutdown()
    os.chdir(cwd)


def get(port, credentials=None, cls=HTTPSConnection, **headers):
    if credentials:
        headers['Authorization'] = "Basic " + b64encode(credentials.encode()).decode()
    kwargs = {'context': ssl._create_unverified_context()} if cls is HTTPSConnection else {}
    c = cls("127.0.0.1", port, timeout=10, **kwargs)
    c.request("GET", "/", headers=headers)
    r = c.getresponse()
    return r, r.read().decode()


def test_authentication(proxy):
    for credentials in [None, "admin:bad", "unknown:secret"]:
        r, _ = get(proxy, credentials)
        assert r.status == 401 and "Basic" in r.headers['WWW-Authenticate']
    for credentials in ["admin:password", "bob:secret"]:
        r, body = get(proxy, credentials, **{'X-Forwarded-User': "forged"})
        # the username is given to the server, not the password
        assert r.status == 200 and body == repr((credentials.split(":")[0], None))
        assert r.headers['X-XSS-Protection'] == "1; mode=block" and r.headers['X-Frame-Options'] == "DENY"


def test_http_is_blocked(proxy):
    for credentials in [None, "bob:secret"]:
        with pytest.raises((HTTPException, OSError)):
            get(proxy, credentials, HTTPConnection)


def test_htpasswd_is_private_and_kept(tmp_path):
    path = str(tmp_path / ".htpasswd")
    create_htpasswd(path, ["me:se:cret", "you:secret"])
    with open(path, 'rb') as f:
        entries = dict(l.strip().split(b":", 1) for l in f)
    assert bcrypt.checkpw(b"se:cret", entries[b"me"]) and bcrypt.checkpw(b"secret", entries[b"you"])
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    with pytest.raises(FileExistsError):
        create_htpasswd(path, ["me:other"])
