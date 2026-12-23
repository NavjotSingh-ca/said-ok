"""Stage 10, third round: Bun and Deno printing (like Node's console.log), and nginx -s reload
when the new configuration cannot be put in place. All of these run inside our own throwaway containers.
"""

import os
import re
import subprocess
import time
import urllib.request

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, expect, write

JS = "for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')"
BUN = "https://bun.sh/docs/runtime/nodejs-apis"
DENO = "https://docs.deno.com/runtime/reference/cli/eval/"
NGINX = "https://nginx.org/en/docs/control.html"
PORT = 18081
PORT2 = 18082       # the new configuration also listens here
CAT = "set -o pipefail, and pipe through cat, which reports write errors"


def printing_cases():
    out = []
    for prog, cmd, url, ver in (("bun", 'bun -e "%s"' % JS, BUN, "bun --version"),
                                ("deno", 'deno eval "%s"' % JS, DENO, "deno --version | head -1")):
        for fault in (F.DevFull(), F.DiskFull(8192)):
            out.append(Case("%s-console-log--%s" % (prog, fault.id), prog, "languages", cmd + " > {out}",
                            "console.log prints each line to standard output.", url,
                            fault, C.OutputEquals(), expect(TEXT), ver, out="out.txt",
                            cures=[Cure("set -o pipefail; " + cmd + " | cat > {out}", CAT)],
                            label="%s app.js > out.txt   (app.js prints with console.log)" % prog))
    return out


# ---- nginx -s reload with a broken configuration

def conf(ctx, root, broken=False):
    d = ctx.dir
    text = """pid %(d)s/nginx.pid;
error_log %(d)s/error.log;
events { worker_connections 64; }
http {
    access_log off;
    client_body_temp_path %(d)s/tmp-body; proxy_temp_path %(d)s/tmp-proxy;
    fastcgi_temp_path %(d)s/tmp-fcgi; uwsgi_temp_path %(d)s/tmp-uwsgi; scgi_temp_path %(d)s/tmp-scgi;
    server {
        listen 127.0.0.1:%(port)d;
        %(extra)s
        root %(d)s/%(root)s;
    }
}
""" % {"d": d, "port": PORT, "root": root, "extra": ("listen 127.0.0.1:%d;" % PORT2) if root == "v2" else ""}
    write(os.path.join(d, "nginx.conf"), text.encode())


def fetch():
    try:
        return urllib.request.urlopen("http://127.0.0.1:%d/index.html" % PORT, timeout=3).read()
    except Exception as e:  # noqa: BLE001
        return ("no answer: %s" % e).encode()


def nginx_teardown_port_wait():
    import socket
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) != 0:
                return
        time.sleep(0.1)
    raise RuntimeError("port %d is still in use from an earlier run" % PORT)


def nginx_setup(ctx):
    for v in ("v1", "v2"):
        os.makedirs(os.path.join(ctx.dir, v))
        write(os.path.join(ctx.dir, v, "index.html"), b"site " + v.encode() + b"\n")
    conf(ctx, "v1")
    nginx_teardown_port_wait()
    r = subprocess.run(["nginx", "-p", ctx.dir, "-c", os.path.join(ctx.dir, "nginx.conf")],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0:
        raise RuntimeError("nginx did not start: " + r.stderr[-400:])
    for _ in range(50):
        if fetch() == b"site v1\n":
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("nginx started but does not serve v1")
    conf(ctx, "v2")                         # the new configuration, to be loaded by the command


def nginx_teardown(ctx):
    # Stop the master by its pid (not with "nginx -s stop", which reads the configuration,
    # and that may be the broken one), then wait until the port is free again.
    import signal
    import socket
    pid_file = os.path.join(ctx.dir, "nginx.pid")
    try:
        pid = int(open(pid_file).read().strip())
        os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        pass
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) != 0:
                return
        time.sleep(0.1)


class ServesNew:
    """The server now serves the new configuration's site."""

    def __call__(self, ctx, run):
        time.sleep(1)
        got = fetch()
        return got == b"site v2\n", "the server answers %r" % got.decode(errors="replace").strip()

    def damage(self, ctx):
        conf(ctx, "v1")
        subprocess.run(["nginx", "-p", ctx.dir, "-c", os.path.join(ctx.dir, "nginx.conf"), "-s", "reload"],
                       capture_output=True, timeout=20)
        time.sleep(1)


class PortTaken(F.Fault):
    """The new configuration is valid, but one of its ports is already taken by another program."""
    needs_trace = False
    id = "port-taken"
    description = "The new configuration listens on a second port, which another program already uses."

    def apply(self, ctx):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", PORT2))
        s.listen(1)
        ctx.blocker = s

    def proof(self, ctx, run):
        time.sleep(1)
        log = os.path.join(ctx.dir, "error.log")
        lines = [l.strip() for l in open(log, errors="replace")
                 if "[emerg]" in l and "bind() to 127.0.0.1:%d failed" % PORT2 in l] if os.path.exists(log) else []
        return bool(lines), ["nginx's own error log: " + l for l in lines[:2]]

    def cleanup(self, ctx):
        s = getattr(ctx, "blocker", None)
        if s:
            s.close()


def nginx_cases():
    cmd = 'nginx -p "$PWD" -c nginx.conf -s reload'
    c = Case("nginx-s-reload--port-taken", "nginx", "services", cmd,
             "nginx -s reload loads the new configuration.", NGINX,
             PortTaken(), ServesNew(), nginx_setup, "nginx -v 2>&1",
             cures=[Cure('nginx -p "$PWD" -c nginx.conf -t && ' + cmd, "test the configuration first with -t"),
                    Cure(cmd + " && sleep 1 && ! tail -n 20 error.log | grep -q emerg",
                         "wait a moment, then look for [emerg] in the error log", "check")],
             label="nginx -s reload")
    c.teardown = nginx_teardown
    c.time_limit = 60
    return [c]


def all_cases():
    return printing_cases() + nginx_cases()


# ---- checks for published lies that had none (the weakest entries)

def add_cures(by_id):
    import hashlib

    def add(case_id, command, label, kind="check"):
        c = by_id.get(case_id)
        if c is not None and all(x.command != command for x in c.cures):
            c.cures = list(c.cures) + [Cure(command, label, kind)]

    not_html = " && ! head -c 1024 {out} | grep -qi -e '<html' -e '<form'"
    for base in ("curl-o", "curl-remote-name", "wget-O", "aria2c"):
        c = by_id.get(base + "--http-login-page")
        if c:
            add(c.id, c.command + not_html, "check that the file is not a web page")

    # Only a checksum from the publisher can catch a cut download when no length was sent.
    for base in ("curl-o", "wget-O"):
        c = by_id.get(base + "--http-cut-no-length")
        if not c:
            continue
        old = c.setup

        def setup(ctx, old=old):
            old(ctx)
            ctx.vars["sha256"] = hashlib.sha256(ctx.expected).hexdigest()
        c.setup = setup
        add(c.id, c.command + " && echo '{sha256}  {out}' | sha256sum -c - > /dev/null",
            "compare with the publisher's SHA-256 checksum")

    for f in ("input-cut", "input-byte-changed"):
        add("zcat-pipe-sort--" + f, "gzip -t data.txt.gz && zcat data.txt.gz | sort > {out}",
            "test the archive first with gzip -t")
    add("optipng-out--disk-full", "optipng -quiet -out {out} in.png && [ -s {out} ]",
        "check that the new file is there and not empty")
    add("tsc--disk-full-middle", by_id["tsc--disk-full-middle"].command + " && [ -s {outdir}/index.js ] && node --check {outdir}/index.js",
        "check that the output is there, not empty, and parses (node --check)")
    add("python-unittest--tests-not-found",
        "python3 -m unittest > log.txt 2>&1; s=$?; cat log.txt; [ $s -eq 0 ] && ! grep -q '^Ran 0 tests' log.txt",
        "fail when it ran 0 tests")
    add("ffmpeg-wav--disk-full-middle", "ffmpeg -nostdin -loglevel error -xerror -i in.wav {out}",
        "add -xerror, so ffmpeg stops at the first error", "safer form")
    for f in ("dev-full", "disk-full-middle"):
        add("awk-print-to-file--" + f, "set -o pipefail; awk '{print}' data.txt | cat > {out}",
            "print to standard output, and pipe through cat, which reports write errors", "safer form")
    add("wget-qO-pipe-tar--http-404", "set -o pipefail; " + by_id["wget-qO-pipe-tar--http-404"].command,
        "set -o pipefail", "safer form")
