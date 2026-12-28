import bcrypt
import logging
import os
from mitmproxy.tools import cmdline
from mitmproxy.tools.dump import DumpMaster
from mitmproxy.tools.main import run
from multiprocessing import Process


HTPASSWD = ".htpasswd"

logger = logging.getLogger("mitmproxy.reverse.proxy")


class AuthMaster(DumpMaster):
    """ Install the default addons and additional security features."""
    def __init__(self, opts):
        super().__init__(opts, with_dumper=False)  # this installs ProxyAuth
        # this shall come before ProxyAuth, otherwise credentials would be asked over HTTP
        self.addons.chain.insert(0, self.addons.register(BlockHttp()))
        self.addons.add(ForwardUser(), SecureHeaders())


class BlockHttp:
    """ Ensure that HTTP cannot be used. """
    def requestheaders(self, flow):
        if not flow.client_conn.tls_established:
            flow.kill()


class ForwardUser:
    """ Give the authenticated username to the server, for its audit logs. """
    def requestheaders(self, flow):
        flow.request.headers.pop("X-Forwarded-User", None)
        if "proxyauth" in flow.metadata:
            flow.request.headers["X-Forwarded-User"] = flow.metadata['proxyauth'][0]


class SecureHeaders:
    """ Add HTTP secure headers to each response. """
    def response(self, flow):
        flow.response.headers['Strict-Transport-Security'] = "max-age=31536000; includeSubDomains; preload"
        flow.response.headers['X-Content-Type-Options'] = "nosniff"
        flow.response.headers['X-Frame-Options'] = "DENY"
        flow.response.headers['X-XSS-Protection'] = "1; mode=block"


def create_htpasswd(path, users):
    """ This function creates an authentication file, only readable by its owner.

    :param path:  path to the authentication file
    :param users: list of credentials, in format "username:password"
    """
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
        for user in users:
            username, password = user.encode().split(b":", 1)
            f.write(username + b":" + bcrypt.hashpw(password, bcrypt.gensalt()) + b"\n")


def run_proxy(namespace):
    """ This function configures and starts a reverse authentication proxy.

    :param namespace: options' namespace
    """
    ns = namespace
    # 1. set the IP according to the chosen mode
    host = ["0.0.0.0", "127.0.0.1"][ns.debug]
    # 2. if no htpasswd file is provided, use the default one, created with the default users if it does not exist yet
    if not ns.htpasswd:
        ns.htpasswd = HTPASSWD
        if not os.path.exists(HTPASSWD):
            create_htpasswd(HTPASSWD, ns.default_users)
            logger.warning("%s created with the default credentials ; please change them !" % HTPASSWD)
    # 3. setup the arguments for the proxy run function
    args = ["--listen-host", host, "-p", str(ns.port), "--proxyauth", "@%s" % ns.htpasswd,
            "--mode", "reverse:http://127.0.0.1:%d/" % (ns.port + 1)]
    if ns.certificate:
        args += ["--certs", str(ns.certificate)]
    # 4. now start the proxy as a separate process, terminated with the main one
    logger.info("Running proxy at {}:{} ...".format(host, ns.port))
    p = Process(target=run, args=(AuthMaster, cmdline.mitmdump, args), daemon=True)
    p.start()
    logger.info("*** You can access scheduler web ui at https://{}:{} ***".format(host, ns.port))
    return p
