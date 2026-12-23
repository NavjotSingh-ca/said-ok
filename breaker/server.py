"""Our own local HTTP server for network faults.

It listens on 127.0.0.1 inside the test container only. The container has no
other network, so no test can reach anyone else's server.

Every run gets its own path, /r/<token>/<name>, and its own behaviour.
Everything the server does is written to a log: that log is the proof.
"""

import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Plan:
    """What the server does for one run's path."""

    def __init__(self, body=b"", mode="ok", status=200, cut_after=None,
                 send_length=True, content_type="application/octet-stream",
                 error_body=None):
        self.body = body
        self.mode = mode            # ok | status | cut
        self.status = status
        self.cut_after = cut_after
        self.send_length = send_length
        self.content_type = content_type
        self.error_body = error_body
        self.log = []               # list of dicts: the proof

    def note(self, **event):
        event["t"] = round(time.time(), 3)
        self.log.append(event)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "said-ok-test-server"

    def log_message(self, *args):  # silence the default stderr log
        pass

    def do_HEAD(self):
        self._serve(head=True)

    def do_GET(self):
        self._serve(head=False)

    def _serve(self, head):
        plan = self.server.plans.get(self.path)
        if plan is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        rng = self.headers.get("Range")
        if plan.mode == "status":
            body = plan.error_body if plan.error_body is not None else (
                b"<!doctype html><html><head><title>%d</title></head>"
                b"<body><h1>Error %d</h1><p>This is an error page.</p></body></html>\n"
                % (plan.status, plan.status))
            self.send_response(plan.status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head:
                self.wfile.write(body)
            plan.note(event="sent-status", status=plan.status, bytes=len(body),
                      range=rng, method=self.command)
            return
        body = plan.body
        self.send_response(200)
        self.send_header("Content-Type", plan.content_type)
        if plan.send_length:
            self.send_header("Content-Length", str(len(body)))
        else:
            self.send_header("Connection", "close")
        self.end_headers()
        if head:
            plan.note(event="sent-head", method="HEAD")
            return
        if plan.mode == "cut":
            part = body[:plan.cut_after]
            self.wfile.write(part)
            self.wfile.flush()
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.close_connection = True
            plan.note(event="cut", sent=len(part), promised=len(body),
                      length_header=plan.send_length, range=rng)
            return
        self.wfile.write(body)
        if not plan.send_length:
            self.close_connection = True
        plan.note(event="sent-ok", sent=len(body), range=rng)


class QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        # A client that gives up mid-transfer is normal in these tests.
        pass


class LocalServer:
    def __init__(self, port=0):
        self.httpd = QuietServer(("127.0.0.1", port), Handler)
        self.httpd.daemon_threads = True
        self.httpd.plans = {}
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def add(self, token, name, plan):
        path = "/r/%s/%s" % (token, name)
        self.httpd.plans[path] = plan
        return "http://127.0.0.1:%d%s" % (self.port, path)

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
