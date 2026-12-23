"""Package managers against our own local package server.

pip and npm are pointed at our server with their usual settings
(PIP_INDEX_URL, npm_config_registry). apt-get reads a sources list in the test
image that points to a mirror on 127.0.0.1:18080, which this file starts and
stops. Nothing reaches a real package server: the container has no network.
"""

import base64
import gzip
import hashlib
import io
import json
import os
import socket
import tarfile
import zipfile

import faults as F
from cases import Case, Cure, write
from server import LocalServer, Plan

PKG_CODE = b"VALUE = 'said-ok test package'\n"
JS_CODE = b"module.exports = 'said-ok test package';\n"


# ---------------------------------------------------------------- pip

def make_wheel():
    buf = io.BytesIO()
    files = {
        "saidokpkg/__init__.py": PKG_CODE + b"# " + b"x" * 200000 + b"\n",
        "saidokpkg-1.0.dist-info/METADATA": b"Metadata-Version: 2.1\nName: saidokpkg\nVersion: 1.0\n",
        "saidokpkg-1.0.dist-info/WHEEL": b"Wheel-Version: 1.0\nGenerator: said-ok\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, data in files.items():
            z.writestr(name, data)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            record.append("%s,sha256=%s,%d" % (name, digest, len(data)))
        record.append("saidokpkg-1.0.dist-info/RECORD,,")
        z.writestr("saidokpkg-1.0.dist-info/RECORD", "\n".join(record) + "\n")
    return buf.getvalue(), files["saidokpkg/__init__.py"]


WHEEL, WHEEL_INIT = make_wheel()


def pip_setup(ctx):
    import subprocess
    # A venv that uses the system's pip (no network needed to set it up).
    subprocess.run(["python3", "-m", "venv", "--without-pip", "--system-site-packages", os.path.join(ctx.dir, "v")], check=True)
    wheel_plan = Plan(body=WHEEL, content_type="application/octet-stream")
    wheel_plan.target = True
    ctx.plans.append(wheel_plan)
    wurl = ctx.server.add(ctx.token, "files/saidokpkg-1.0-py3-none-any.whl", wheel_plan)
    sha = hashlib.sha256(WHEEL).hexdigest()
    index = ('<!doctype html><html><body><a href="%s#sha256=%s">saidokpkg-1.0-py3-none-any.whl</a></body></html>'
             % (wurl, sha)).encode()
    ctx.server.add(ctx.token, "simple/saidokpkg/", Plan(body=index, content_type="text/html"))
    base = wurl.split("/files/")[0]
    ctx.env.update({"PIP_INDEX_URL": base + "/simple/", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                    "PIP_NO_CACHE_DIR": "1", "PIP_RETRIES": "0", "PIP_TIMEOUT": "10"})


class PipInstalled:
    def __call__(self, ctx, run):
        import glob
        hits = glob.glob(os.path.join(ctx.dir, "v", "lib", "python3*", "site-packages", "saidokpkg", "__init__.py"))
        if not hits:
            return False, "saidokpkg is not installed in the venv"
        if open(hits[0], "rb").read() != WHEEL_INIT:
            return False, "saidokpkg is installed but its file is different"
        return True, "saidokpkg is installed with the right content"

    def damage(self, ctx):
        import glob
        p = glob.glob(os.path.join(ctx.dir, "v", "lib", "python3*", "site-packages", "saidokpkg", "__init__.py"))[0]
        open(p, "wb").write(b"broken\n")


# ---------------------------------------------------------------- npm

def make_tgz():
    buf = io.BytesIO()
    files = {"package/package.json": json.dumps({"name": "saidokpkg", "version": "1.0.0", "main": "index.js"}).encode(),
             "package/index.js": JS_CODE + b"// " + b"x" * 200000 + b"\n"}
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o644
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue(), files["package/index.js"]


TGZ, TGZ_INDEX = make_tgz()


def npm_setup(ctx):
    write(os.path.join(ctx.dir, "package.json"), b'{"name":"app","version":"1.0.0","private":true}')
    tgz_plan = Plan(body=TGZ, content_type="application/octet-stream")
    tgz_plan.target = True
    ctx.plans.append(tgz_plan)
    turl = ctx.server.add(ctx.token, "saidokpkg/-/saidokpkg-1.0.0.tgz", tgz_plan)
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(TGZ).digest()).decode()
    doc = {"name": "saidokpkg", "dist-tags": {"latest": "1.0.0"},
           "versions": {"1.0.0": {"name": "saidokpkg", "version": "1.0.0",
                                  "dist": {"tarball": turl, "integrity": integrity,
                                           "shasum": hashlib.sha1(TGZ).hexdigest()}}}}
    ctx.server.add(ctx.token, "saidokpkg", Plan(body=json.dumps(doc).encode(), content_type="application/json"))
    base = turl.split("saidokpkg/-/")[0]
    ctx.env.update({"npm_config_registry": base, "npm_config_cache": os.path.join(ctx.dir, ".npm-cache"),
                    "npm_config_audit": "false", "npm_config_fund": "false", "npm_config_update_notifier": "false",
                    "npm_config_fetch_retries": "0", "npm_config_fetch_timeout": "10000"})


class NpmInstalled:
    def __call__(self, ctx, run):
        p = os.path.join(ctx.dir, "node_modules", "saidokpkg", "index.js")
        if not os.path.exists(p):
            return False, "node_modules/saidokpkg is missing"
        if open(p, "rb").read() != TGZ_INDEX:
            return False, "node_modules/saidokpkg/index.js has other content"
        return True, "saidokpkg is installed with the right content"

    def damage(self, ctx):
        open(os.path.join(ctx.dir, "node_modules", "saidokpkg", "index.js"), "wb").write(b"broken\n")


# ---------------------------------------------------------------- apt-get

MIRROR_PORT = 18080
LISTS_GLOB = "/var/lib/apt/lists/127.0.0.1*Packages*"
MIRROR = {"server": None}


def _mirror():
    """Our apt mirror on the fixed port the test image's sources list names."""
    if MIRROR["server"] is None:
        MIRROR["server"] = LocalServer(port=MIRROR_PORT)
    return MIRROR["server"]


def apt_setup(ctx):
    srv = _mirror()
    srv.httpd.plans.clear()
    stanza = ("Package: saidok-%s\nVersion: 1.0\nArchitecture: all\nMaintainer: Said OK <test@example.invalid>\n"
              "Filename: pool/saidok-%s_1.0_all.deb\nSize: 1000\nSHA256: %s\nDescription: test package\n\n"
              % (ctx.token, ctx.token, "0" * 64)).encode()
    packages = stanza * 1 + b"".join(
        ("Package: filler-%d\nVersion: 1.0\nArchitecture: all\nMaintainer: x <x@example.invalid>\nFilename: pool/f%d.deb\n"
         "Size: 1\nSHA256: %s\nDescription: filler\n\n" % (i, i, "0" * 64)).encode() for i in range(2000))
    gz = gzip.compress(packages)
    import email.utils
    release = ("Origin: said-ok\nLabel: said-ok\nDate: " + email.utils.formatdate(usegmt=True) +
               "\nArchitectures: all amd64\nSHA256:\n %s %d Packages\n %s %d Packages.gz\n"
               % (hashlib.sha256(packages).hexdigest(), len(packages), hashlib.sha256(gz).hexdigest(), len(gz))).encode()
    pk = Plan(body=gz, content_type="application/gzip")
    pk.target = True
    plain = Plan(body=packages, content_type="text/plain")
    plain.target = True
    ctx.plans += [pk, plain]
    srv.httpd.plans["/repo/./Packages.gz"] = pk
    srv.httpd.plans["/repo/Packages.gz"] = pk
    srv.httpd.plans["/repo/./Packages"] = plain
    srv.httpd.plans["/repo/Packages"] = plain
    rel = Plan(body=release, content_type="text/plain")
    srv.httpd.plans["/repo/./Release"] = rel
    srv.httpd.plans["/repo/Release"] = rel
    ctx.apt_token = ctx.token


class AptListsFresh:
    """apt's package list for our mirror holds this run's package (so it was downloaded now)."""

    def __call__(self, ctx, run):
        import glob
        hits = [h for h in glob.glob(LISTS_GLOB) if not h.endswith(".lz4")]
        if not hits:
            return False, "apt has no package list for the mirror"
        text = b"".join(open(h, "rb").read() for h in hits)
        if ("Package: saidok-%s\n" % ctx.apt_token).encode() in text:
            return True, "apt's list for the mirror is this run's list"
        return False, "apt's list for the mirror is an older one (this run's package is not in it)"

    def damage(self, ctx):
        # The list belongs to root, so it cannot be changed; instead the checker is
        # asked about a package that is not in it, and must say no.
        ctx.apt_token = ctx.token + "-not-there"


class MirrorDown(F.Fault):
    id = "mirror-down"
    description = "The mirror does not answer: nothing listens on its address."

    def apply(self, ctx):
        srv = MIRROR["server"]
        if srv is not None:
            srv.stop()
            MIRROR["server"] = None
        s = socket.socket()
        try:
            s.settimeout(2)
            refused = s.connect_ex(("127.0.0.1", MIRROR_PORT)) != 0
        finally:
            s.close()
        ctx.notes["mirror_refused"] = refused

    def proof(self, ctx, run):
        ok = ctx.notes.get("mirror_refused") is True
        return ok, ["a connection to 127.0.0.1:%d was refused just before the run" % MIRROR_PORT]


def apt_teardown(ctx):
    pass


PIP = "https://pip.pypa.io/en/stable/cli/pip_install/"
NPM = "https://docs.npmjs.com/cli/commands/npm-install"
APT = "https://manpages.ubuntu.com/manpages/noble/man8/apt-get.8.html"


def pkg_cases():
    out = []
    for fault in (F.HttpStatus(404), F.HttpStatus(500), F.HttpCut()):
        out.append(Case("pip-install--" + fault.id, "pip", "packages", "v/bin/python -m pip install -q saidokpkg",
                        "pip install downloads the package and installs it.", PIP, fault, PipInstalled(),
                        pip_setup, "python3 -m pip --version", label="pip install saidokpkg   (inside a venv)",
                        programs=["python3"], time_limit=120))
        out.append(Case("npm-install--" + fault.id, "npm", "packages", "npm install --no-save saidokpkg",
                        "npm install downloads the package into node_modules.", NPM, fault, NpmInstalled(),
                        npm_setup, "npm --version", label="npm install saidokpkg", time_limit=120))
    for fault in (F.HttpStatus(404), F.HttpStatus(500), MirrorDown()):
        c = Case("apt-get-update--" + fault.id, "apt-get", "packages", "sudo apt-get update -qq",
                 "apt-get update downloads the package lists from the sources.", APT, fault, AptListsFresh(),
                 apt_setup, "apt-get --version | head -1", label="sudo apt-get update", programs=["apt-get"],
                 time_limit=120,
                 cures=[Cure("sudo apt-get update -qq --error-on=any", "add --error-on=any")])
        c.traced = False      # sudo cannot run under strace; the exit code is read two ways without it
        out.append(c)
    return out


ALL = pkg_cases()
