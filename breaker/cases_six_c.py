"""Stage 6 cases, part 3: more package managers (against our own local server),
formatters and build tools on a full disk, and a few more database commands.
"""

import base64
import hashlib
import json
import os

import checkers as C
import faults as F
from cases import Case, Cure, write
from cases_pkg import (TGZ, NpmInstalled, PipInstalled, WHEEL, npm_setup, pip_setup)
from cases_six import AllRowsPresent, FileEquals, InPlaceDiskFull, setup_with

SMALL = 8192


# ---------------------------------------------------------------- package managers

def pip_req_setup(ctx):
    pip_setup(ctx)
    write(os.path.join(ctx.dir, "requirements.txt"), b"saidokpkg==1.0\n")


class PipDownloaded:
    def __call__(self, ctx, run):
        p = os.path.join(ctx.dir, "dl", "saidokpkg-1.0-py3-none-any.whl")
        if not os.path.exists(p):
            return False, "dl/saidokpkg-1.0-py3-none-any.whl is missing"
        same = open(p, "rb").read() == WHEEL
        return same, "the wheel is %s" % ("there and whole" if same else "there but different")

    def damage(self, ctx):
        p = os.path.join(ctx.dir, "dl", "saidokpkg-1.0-py3-none-any.whl")
        open(p, "wb").write(b"broken")


def uv_setup(ctx):
    pip_setup(ctx)
    base = ctx.env["PIP_INDEX_URL"]
    ctx.env.update({"UV_INDEX_URL": base, "UV_NO_CACHE": "1", "UV_HTTP_TIMEOUT": "10",
                    "VIRTUAL_ENV": os.path.join(ctx.dir, "v"), "UV_PYTHON_DOWNLOADS": "never"})


def npm_lock_setup(ctx):
    npm_setup(ctx)
    reg = ctx.env["npm_config_registry"]
    turl = reg.rstrip("/") + "/saidokpkg/-/saidokpkg-1.0.0.tgz"
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(TGZ).digest()).decode()
    pkg = {"name": "app", "version": "1.0.0", "private": True, "dependencies": {"saidokpkg": "1.0.0"}}
    lock = {"name": "app", "version": "1.0.0", "lockfileVersion": 3, "requires": True,
            "packages": {"": {"name": "app", "version": "1.0.0", "dependencies": {"saidokpkg": "1.0.0"}},
                         "node_modules/saidokpkg": {"version": "1.0.0", "resolved": turl, "integrity": integrity}}}
    write(os.path.join(ctx.dir, "package.json"), json.dumps(pkg).encode())
    write(os.path.join(ctx.dir, "package-lock.json"), json.dumps(lock).encode())


def yarn_setup(ctx):
    npm_setup(ctx)
    pkg = {"name": "app", "version": "1.0.0", "private": True, "dependencies": {"saidokpkg": "1.0.0"}}
    write(os.path.join(ctx.dir, "package.json"), json.dumps(pkg).encode())
    # pnpm keeps a shared store and a metadata cache; both stay inside this run's folder.
    write(os.path.join(ctx.dir, ".npmrc"), ("store-dir=%s\ncache-dir=%s\n" % (
        os.path.join(ctx.dir, ".pnpm-store"), os.path.join(ctx.dir, ".pnpm-cache"))).encode())
    ctx.env.update({"YARN_CACHE_FOLDER": os.path.join(ctx.dir, ".yarn-cache"), "YARN_ENABLE_TELEMETRY": "0",
                    "npm_config_store_dir": os.path.join(ctx.dir, ".pnpm-store"),
                    "YARN_REGISTRY": ctx.env["npm_config_registry"]})


def package_cases():
    out = []
    for fault in (F.HttpStatus(404), F.HttpStatus(500), F.HttpCut()):
        out.append(Case("pip-install-r--" + fault.id, "pip", "packages", "v/bin/python -m pip install -q -r requirements.txt",
                        "pip install -r installs every package named in the file.", "https://pip.pypa.io/en/stable/cli/pip_install/",
                        fault, PipInstalled(), pip_req_setup, "python3 -m pip --version",
                        label="pip install -r requirements.txt   (inside a venv)", programs=["python3"], time_limit=120))
        out.append(Case("pip-download--" + fault.id, "pip", "packages", "v/bin/python -m pip download -q -d dl saidokpkg",
                        "pip download saves the package file into the folder.", "https://pip.pypa.io/en/stable/cli/pip_download/",
                        fault, PipDownloaded(), pip_setup, "python3 -m pip --version",
                        label="pip download -d dl saidokpkg", programs=["python3"], time_limit=120))
        out.append(Case("uv-pip-install--" + fault.id, "uv", "packages", "uv pip install -q saidokpkg",
                        "uv pip install downloads the package and installs it.", "https://docs.astral.sh/uv/pip/packages/",
                        fault, PipInstalled(), uv_setup, "uv --version", label="uv pip install saidokpkg   (inside a venv)",
                        time_limit=120))
        out.append(Case("npm-ci--" + fault.id, "npm", "packages", "npm ci",
                        "npm ci installs exactly the packages in package-lock.json.", "https://docs.npmjs.com/cli/commands/npm-ci",
                        fault, NpmInstalled(), npm_lock_setup, "npm --version", time_limit=120))
        out.append(Case("yarn-install--" + fault.id, "yarn", "packages", "yarn install --silent --non-interactive",
                        "yarn install downloads the packages in package.json into node_modules.",
                        "https://classic.yarnpkg.com/lang/en/docs/cli/install/",
                        fault, NpmInstalled(), yarn_setup, "yarn --version", label="yarn install", time_limit=120))
        out.append(Case("pnpm-install--" + fault.id, "pnpm", "packages", "pnpm install --silent",
                        "pnpm install downloads the packages in package.json into node_modules.", "https://pnpm.io/cli/install",
                        fault, PnpmInstalled(), yarn_setup, "pnpm --version", label="pnpm install", time_limit=300,
                        notes="pnpm retries a failed download several times with growing waits, so its time limit is 300 seconds."))
    return out


class PnpmInstalled(NpmInstalled):
    """pnpm links node_modules/saidokpkg to its store; reading through the link is fine."""


# ---------------------------------------------------------------- formatters and build tools on a full disk

PY_UGLY = b"".join(b"x%04d=%d\n" % (i, i) for i in range(4000))
PY_BLACK = b"".join(b"x%04d = %d\n" % (i, i) for i in range(4000))
JS_UGLY = b"".join(b"const x%04d=%d\n" % (i, i) for i in range(4000))
JS_PRETTY = b"".join(b"const x%04d = %d;\n" % (i, i) for i in range(4000))
TS_SRC = b"".join(b"export const value%04d: number = %d;\n" % (i, i) for i in range(3000))
TS_TOKENS = [b"value%04d = %d;" % (i, i) for i in range(3000)]
# esbuild writes 1000 as 1e3, so its output is checked for the names only.
ESBUILD_TOKENS = [b"value%04d = " % i for i in range(3000)]


def inplace(name, ugly, pretty):
    def setup(ctx):
        write(os.path.join(ctx.dir, name), ugly)
        ctx.inplace_name = name
        ctx.vars["file"] = name
        ctx.expected = pretty
    return setup


def tsc_setup(ctx):
    write(os.path.join(ctx.dir, "src", "index.ts"), TS_SRC)
    ctx.vars["outdir"] = os.path.join(ctx.dir, "dist")
    ctx.vars["out"] = os.path.join(ctx.dir, "dist", "index.js")


class TscOnFullDisk(F.DiskFull):
    def apply(self, ctx):
        super().apply(ctx)
        ctx.vars["outdir"] = ctx.small_dir
        ctx.vars["out"] = os.path.join(ctx.small_dir, "index.js")


def code_tool_cases():
    out = []
    specs = [
        ("black", "black", "black -q {file}", "app.py", PY_UGLY, PY_BLACK,
         "black reformats the file in place.", "https://black.readthedocs.io/en/stable/usage_and_configuration/the_basics.html",
         "black --version | head -1"),
        ("ruff-format", "ruff", "ruff format -q {file}", "app.py", PY_UGLY, PY_BLACK,
         "ruff format reformats the file in place.", "https://docs.astral.sh/ruff/formatter/", "ruff --version"),
        ("prettier-write", "prettier", "prettier --write --log-level warn {file}", "app.js", JS_UGLY, JS_PRETTY,
         "prettier --write reformats the file in place.", "https://prettier.io/docs/en/cli.html#--write", "prettier --version"),
    ]
    for cid, tool, cmd, name, ugly, pretty, promise, url, ver in specs:
        out.append(Case("%s--disk-full-middle" % cid, tool, "code tools", cmd, promise, url, InPlaceDiskFull(4096),
                        FileEquals(), inplace(name, ugly, pretty), ver, out=name, time_limit=120,
                        label=cmd.replace("{file}", name)))
    out.append(Case("tsc--disk-full-middle", "tsc", "code tools",
                    "tsc --target es2020 --module commonjs --outDir {outdir} src/index.ts",
                    "tsc compiles the TypeScript files into the output folder.", "https://www.typescriptlang.org/docs/handbook/compiler-options.html",
                    TscOnFullDisk(SMALL), AllRowsPresent(TS_TOKENS, "exports"), tsc_setup, "tsc --version", time_limit=120,
                    label="tsc --outDir dist src/index.ts"))
    out.append(Case("esbuild--disk-full-middle", "esbuild", "code tools",
                    "esbuild src/index.ts --bundle --format=esm --log-level=warning --outfile={out}",
                    "esbuild bundles the code into the output file.", "https://esbuild.github.io/api/#outfile",
                    F.DiskFull(SMALL), AllRowsPresent(ESBUILD_TOKENS, "exports"), tsc_setup_out, "esbuild --version",
                    out="bundle.js", label="esbuild src/index.ts --bundle --outfile=bundle.js"))
    return out


def tsc_setup_out(ctx):
    write(os.path.join(ctx.dir, "src", "index.ts"), TS_SRC)


ALL_PARTS = [package_cases, code_tool_cases]


def all_cases():
    out = []
    for f in ALL_PARTS:
        out.extend(f())
    return out
