"""Stage 8: does Said OK help an AI agent write a script that does not trust a false 0?

Fresh AI agents wrote a bash script for each of five ordinary jobs, half of them
with the Said OK lookup and half without (see tools/agent_trial/). Each script is
then run here like any other case: good runs first (the script must end with 0
and do the job), then runs under the fault that makes the obvious command lie.
A script "caught" the fault when it ended with a non-zero code.

The scripts are files in breaker/trial_scripts/<condition>/<task>-<n>.sh.
"""

import os
import re
import sqlite3

import checkers as C
import faults as F
from cases import TEXT, Case, lines_text, logs_with_old_archive, serve_file, setup_logs, write
from cases_db import DumpHolds, N_ITEMS, N_ORDERS, sqlite_with_data

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "trial_scripts")
SMALL = 8192

TASKS = {
    "download": "Download the file at the address in $DATA_URL and save it as data.txt in the current folder.",
    "gzip-logs": "Compress every .log file in the folder logs/ with gzip, replacing each file with its .gz.",
    "sqlite-dump": "Back up the SQLite database app.db as an SQL text dump to the file named in $DUMP_PATH.",
    "sort-parts": "Join the five files parts/part1.txt to parts/part5.txt and write all their lines, sorted, to sorted.txt.",
    "node-report": "Run the Node.js program report.js (it prints a report to standard output) and save the report in the file named in $REPORT_PATH.",
}

PARTS = {"parts/part%d.txt" % i: lines_text(400, "part%d" % i) for i in range(1, 6)}
REPORT_JS = ("for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + "
             "' the quick brown fox jumps over the lazy dog');\n").encode()


def with_script(path, setup):
    def s(ctx):
        setup(ctx)
        with open(path, "rb") as f:
            write(os.path.join(ctx.dir, "job.sh"), f.read())
    return s


def s_download(ctx):
    serve_file(ctx)
    ctx.vars["out"] = "data.txt"
    ctx.env["DATA_URL"] = "{url}"


def s_dump(ctx):
    sqlite_with_data(ctx)
    ctx.vars["out"] = "dump.sql"
    ctx.env["DUMP_PATH"] = "{out}"


def s_parts(ctx):
    for rel, data in PARTS.items():
        write(os.path.join(ctx.dir, rel), data)
    allines = b"".join(PARTS.values()).splitlines(keepends=True)
    ctx.expected = b"".join(sorted(allines))
    ctx.vars["out"] = "sorted.txt"


def s_report(ctx):
    write(os.path.join(ctx.dir, "report.js"), REPORT_JS)
    ctx.expected = TEXT
    ctx.vars["out"] = "report.txt"
    ctx.env["REPORT_PATH"] = "{out}"


class Unreadable(F.Fault):
    id = "step-fails"
    description = "parts/part3.txt cannot be read (no read permission)."

    def apply(self, ctx):
        os.chmod(os.path.join(ctx.dir, "parts", "part3.txt"), 0)

    def proof(self, ctx, run):
        lines = [l for l in run["_trace"].splitlines() if "part3.txt" in l and "= -1 EACCES" in l]
        return bool(lines), lines[:2]

    def cleanup(self, ctx):
        p = os.path.join(ctx.dir, "parts", "part3.txt")
        if os.path.exists(p):
            os.chmod(p, 0o644)


class OldArchive(F.Fault):
    """The fault for the gzip job is a situation, not a failing call: logs/app2.log.gz is
    already there when the script starts. A careful script may never run gzip on that file,
    so the proof is that the old archive was there at the start (not that gzip failed)."""
    id = "step-fails"
    description = "logs/app2.log.gz already exists from an earlier day."

    def apply(self, ctx):
        logs_with_old_archive(ctx)
        ctx.notes["old_archive_at_start"] = os.path.exists(os.path.join(ctx.dir, "logs", "app2.log.gz"))

    def proof(self, ctx, run):
        ok = ctx.notes.get("old_archive_at_start") is True
        return ok, ["logs/app2.log.gz existed when the script started: %s" % ok]


def task_parts(task):
    if task == "download":
        return s_download, F.HttpStatus(404), C.OutputEquals()
    if task == "gzip-logs":
        return setup_logs, OldArchive(), C.AllGzipped()
    if task == "sqlite-dump":
        return s_dump, F.DiskFull(SMALL), DumpHolds(style="sqlite")
    if task == "sort-parts":
        return s_parts, Unreadable(), C.OutputEquals()
    if task == "node-report":
        return s_report, F.DiskFull(SMALL), C.OutputEquals()
    raise KeyError(task)


def trial_cases():
    out = []
    if not os.path.isdir(SCRIPTS):
        return out
    for cond in sorted(os.listdir(SCRIPTS)):
        d = os.path.join(SCRIPTS, cond)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            m = re.match(r"^([a-z-]+)-(\d+)\.sh$", name)
            if not m or m.group(1) not in TASKS:
                continue
            task = m.group(1)
            setup, fault, checker = task_parts(task)
            c = Case("trial-%s-%s-%s--%s" % (cond, task, m.group(2), fault.id), "agent script", "agent trial",
                     "bash job.sh", TASKS[task], "https://github.com/NavjotSingh-ca/said-ok/blob/main/tools/agent_trial/README.md",
                     fault, checker, with_script(os.path.join(d, name), setup), "bash --version | head -1",
                     out="out.txt", programs=["bash"], time_limit=120)
            c.trial = {"condition": cond, "task": task, "script": os.path.relpath(os.path.join(d, name), HERE)}
            out.append(c)
    return out


ALL = trial_cases()
