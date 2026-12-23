"""Run cases inside the test container and write one raw record per case.

Usage (inside the container; the host script `break` does this for you):
    python3 -I /breaker/run_case.py --out /out CASE_ID [CASE_ID ...]
    python3 -I /breaker/run_case.py --out /out --all
"""

import argparse
import json
import os
import secrets
import sys
import tempfile
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import core  # noqa: E402
import faults as F  # noqa: E402
from registry import BY_ID, CASES  # noqa: E402
from server import LocalServer  # noqa: E402

WORKROOT = os.path.expanduser("~/work")
CACHE = os.path.expanduser("~/cache")


class Ctx:
    def __init__(self, case, server):
        self.dir = tempfile.mkdtemp(prefix="run-", dir=WORKROOT)
        self.token = secrets.token_hex(6)
        self.server = server
        self.plans = []
        self.vars = {"out": case.out, "url": ""}
        self.notes = {}
        self.inject = None
        self.fault_on = False
        self.expected = None
        self.cache = CACHE
        self.env = dict(getattr(case, "env", None) or {})

    def path(self, var):
        p = self.vars[var]
        return p if os.path.isabs(p) else os.path.join(self.dir, p)

    def render(self, template):
        out = template
        for k, v in self.vars.items():
            out = out.replace("{" + k + "}", v)
        return out


def public_log():
    """True where the log is public: GitHub's machines."""
    return os.environ.get("SAIDOK_RUNNER", "local").startswith("github")


def security_lie(rec):
    counts = rec.get("verdict_counts") or {}
    return rec.get("family") == "security" and any(counts.get(v) for v in ("Silent lie", "Quiet lie"))


def one_run(case, server, faulty, command_template=None, keep_trace=False, damage_check=False):
    ctx = Ctx(case, server)
    try:
        case.setup(ctx)
        if faulty:
            case.fault.apply(ctx)
        command = ctx.render(command_template or case.command)
        # A fault may set a limit in the shell that runs the command (ulimit), before the command itself.
        command = getattr(ctx, "command_prefix", "") + command
        # Environment values may name a path or address that the fault changed ({out}, {url}).
        ctx.env = {k: ctx.render(v) for k, v in ctx.env.items()}
        if getattr(case, "traced", True) and os.environ.get("SAIDOK_NO_STRACE") != "1":
            run = core.run_traced(command, ctx.dir, env=ctx.env, inject=ctx.inject, time_limit=case.time_limit,
                                  shell=case.shell, extra_calls=getattr(case, "extra_calls", None))
        else:
            run = core.run_untraced(command, ctx.dir, env=ctx.env, time_limit=case.time_limit, shell=case.shell)
        done, detail = case.checker(ctx, run)
        result = {k: v for k, v in run.items() if not k.startswith("_")}
        result["exit_agrees"] = run["strace_exit"] == run["exit_code"]
        result["printed_message"] = core.printed_message(run)
        result["checker"] = {"done": done, "detail": detail}
        if faulty:
            proven, evidence = case.fault.proof(ctx, run)
        else:
            proven, evidence = None, []
        result["fault_proven"] = proven
        result["fault_evidence"] = evidence
        if faulty:
            result["verdict"] = core.decide(run["timed_out"], proven, result["exit_agrees"],
                                            done, run["exit_code"], result["printed_message"])
        if keep_trace and run["_trace_raw"]:
            result["strace_gz_b64"] = core.pack_trace(run["_trace_raw"])
        if damage_check and done is not True:
            result["checker_selftest"] = {"ok": False, "detail": "not tried: the good run's result was not done"}
        elif damage_check:
            # METHOD.md rule 2: damage the good result, the checker must say no.
            case.checker.damage(ctx)
            d_done, d_detail = case.checker(ctx, run)
            result["checker_selftest"] = {"done_after_damage": d_done, "detail": d_detail,
                                          "ok": d_done is False}
        if ctx.notes:
            result["notes"] = ctx.notes
        return result
    finally:
        case.fault.cleanup(ctx)
        if getattr(case, "teardown", None):
            case.teardown(ctx)
        core.remove_run_dir(ctx.dir, WORKROOT)



def tool_version(case):
    """The tool's own version line. macOS's own tools have no version option and print their
    usage; then say so, with the system version, and where the program is."""
    import re
    import platform
    v = core.sh("{ %s; } 2>&1" % case.version)
    if platform.system() == "Darwin" and re.search(r"illegal option|unrecognized option|invalid option|^usage:", v, re.I | re.M):
        prog = (case.programs() or [""])[0]
        path = core.sh("command -v %s" % prog).strip() if prog else ""
        return "macOS %s's own %s (%s), which has no version option" % (platform.mac_ver()[0], prog, path)
    return v


def run_case(case, server, repeats=None):
    n = repeats or case.repeats
    record = {
        "case": case.id, "tool": case.tool, "family": case.family,
        "command": case.command, "out": case.out, "label": case.label, "promise": case.promise, "promise_url": case.promise_url,
        "fault": case.fault.describe(), "repeats": n, "time_limit_s": case.time_limit,
        "version": tool_version(case), "notes": case.notes,
        "programs": core.sh("for p in %s; do printf '%%s -> %%s\\n' \"$p\" \"$(readlink -f \"$(command -v $p)\")\"; done" % " ".join(case.programs())),
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "status": "ok", "problems": [],
    }
    if getattr(case, "trial", None):
        record["trial"] = case.trial
    import shutil as _sh
    missing = [p for p in case.programs() if not _sh.which(p)]
    if not missing and os.environ.get("SAIDOK_NO_STRACE") == "1" and getattr(case.fault, "needs_trace", True):
        record["status"] = "not applicable"
        record["problems"] = ["the proof for this fault needs strace, which this system does not have"]
        return record
    if getattr(case, "on_host", False) and os.environ.get("SAIDOK_RUNNER") != "github-actions-host":
        record["status"] = "not applicable"
        record["problems"] = ["runs only directly on a fresh GitHub machine (.github/workflows/host.yml)"]
        return record
    if not missing and sys.platform == "darwin" and isinstance(case.fault, F.DiskFull) and os.environ.get("SAIDOK_MAC_DISK") != "1":
        # METHOD.md: on macOS we found no small disk where a full disk can be made and proven
        # (HFS+ and FAT runs broke or failed late, APFS frees space too late). Set SAIDOK_MAC_DISK=1 to try.
        record["status"] = "not applicable"
        record["problems"] = ["no small disk on macOS where the full disk can be made and proven (METHOD.md)"]
        return record
    if missing:
        # Not on this system (for example apt-get on Alpine): nothing to test, nothing published.
        record["status"] = "not applicable"
        record["problems"] = ["not installed here: " + ", ".join(missing)]
        return record
    if case.prepare:
        # Done once per case, outside every run folder (for example: compile a program).
        record["prepared"] = case.prepare(CACHE)
    record["shell"] = case.shell
    # Rule 1: good runs first. Rule 2: the checker can say no, after every good run.
    good = [one_run(case, server, False, damage_check=True) for _ in range(n)]
    record["good_runs"] = good
    for i, g in enumerate(good):
        if g["timed_out"] or g["exit_code"] != 0 or g["checker"]["done"] is not True or not g["exit_agrees"]:
            record["problems"].append("good run %d failed: exit %s, checker %s" % (i, g["exit_code"], g["checker"]))
        if not g["checker_selftest"]["ok"]:
            record["problems"].append("good run %d: checker did not notice the damaged result" % i)
    if record["problems"]:
        record["status"] = "broken test"
        return record
    # The fault runs. Keep the strace log of each one (rule 10).
    faulty = [one_run(case, server, True, keep_trace=True) for _ in range(n)]
    record["fault_runs"] = faulty
    counts = {}
    for r in faulty:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    record["verdict_counts"] = counts
    # Cures: under the fault (must be caught) and in good runs (must stay quiet).
    lied = any(r["verdict"] in ("Silent lie", "Quiet lie") for r in faulty)
    record["cures"] = []
    if lied:
        for cure in case.cures:
            under = [one_run(case, server, True, command_template=cure.command) for _ in range(n)]
            calm = [one_run(case, server, False, command_template=cure.command) for _ in range(n)]
            proven = [r for r in under if r["fault_proven"]]
            caught = [r for r in proven if r["exit_code"] != 0]
            false_alarms = [r for r in calm if r["exit_code"] != 0 or r["checker"]["done"] is not True]
            record["cures"].append({
                "label": cure.label, "kind": cure.kind, "command": cure.command,
                "caught": len(caught), "under_fault": len(proven),
                "not_a_test": len(under) - len(proven),
                "false_alarms": len(false_alarms), "good_runs": len(calm),
                "works": len(proven) == n and len(caught) == n and not false_alarms,
                "examples": {"under_fault": under[0], "good": calm[0]},
            })
    record["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if args.list:
        for c in CASES:
            print(c.id)
        return 0
    if os.getuid() == 0:
        print("refusing to run as root (METHOD.md rule 8)", file=sys.stderr)
        return 2
    os.makedirs(WORKROOT, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    selected = CASES if args.all else [BY_ID[i] for i in args.ids]
    env = core.environment()
    recorder = core.recorder_selftest(WORKROOT)
    server = LocalServer()
    failures = 0
    for case in selected:
        print("running %s ..." % case.id, file=sys.stderr, flush=True)
        try:
            rec = run_case(case, server, args.repeats)
        except Exception:
            rec = {"case": case.id, "status": "error", "problems": [traceback.format_exc()]}
            failures += 1
        rec["environment"] = env
        rec["recorder_selftest"] = recorder
        path = os.path.join(args.out, case.id + ".json")
        with open(path + ".tmp", "w") as f:
            json.dump(rec, f, indent=1, sort_keys=True)
        os.replace(path + ".tmp", path)
        summary = rec.get("verdict_counts") or rec.get("status")
        if public_log() and security_lie(rec):
            # A security tool that says "verified" when it was not is reported privately first (METHOD.md).
            print("  %s: held back (security result; the record stays on this machine)" % case.id, file=sys.stderr, flush=True)
            continue
        print("  %s: %s" % (case.id, summary), file=sys.stderr, flush=True)
        for cure in rec.get("cures", []):
            print("    cure %r: caught %d of %d, false alarms %d of %d" % (
                cure["label"], cure["caught"], cure["under_fault"], cure["false_alarms"], cure["good_runs"]),
                file=sys.stderr, flush=True)
    server.stop()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
