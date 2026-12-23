"""Stage 5: the systematic sweep. Fail each kind of system call in turn.

For each command, a good run is traced first. From that trace we pick the
calls that touch the command's own data (its input, its output, its pipes),
and then fail them one at a time with strace --inject:

    write, writev, pwrite64 ...   ENOSPC, then EIO
    read, readv, pread64          EIO
    close, fsync, fdatasync       EIO
    openat (of a data file)       EACCES
    rename, ftruncate, copy_file_range, sendfile, splice   EIO

strace counts calls per process, so "write number 3" fails the third write
of every process that makes three writes. For each kind of call we try the
first, a middle and the last number seen on a data file in the good run.
Every point is repeated 5 times (METHOD.md rule 5). The verdicts are the same
as in the main tests; the proof is strace's own "(INJECTED)" mark.

Usage (inside the container; `./break sweep` does this for you):
    python3 -I /breaker/sweep.py --out /out CASE_ID [CASE_ID ...]
    python3 -I /breaker/sweep.py --out /out --all
"""

import argparse
import copy
import json
import os
import re
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import core  # noqa: E402
import run_case as rc  # noqa: E402
from faults import Inject  # noqa: E402
from registry import CASES  # noqa: E402
from server import LocalServer  # noqa: E402

ERRNOS = {
    "write": ["ENOSPC", "EIO"], "writev": ["ENOSPC", "EIO"], "pwrite64": ["ENOSPC", "EIO"],
    "pwritev": ["ENOSPC", "EIO"],
    "read": ["EIO"], "readv": ["EIO"], "pread64": ["EIO"],
    "close": ["EIO"], "fsync": ["EIO"], "fdatasync": ["EIO"],
    "openat": ["EACCES"],
    "rename": ["EIO"], "renameat": ["EIO"], "renameat2": ["EIO"],
    "ftruncate": ["EIO"], "copy_file_range": ["EIO"], "sendfile": ["EIO"], "splice": ["EIO"],
}
READS = ["read", "readv", "pread64"]
POINTS_PER_CALL = 3
LINE = re.compile(r"^(\d+)\s+([a-z0-9_]+)\((.*)$")
FD_ARG = re.compile(r"^(\d+)<([^>]*)>")
DATA_ROOTS = (rc.WORKROOT, "/small/", "/tmp/")


def sweep_cases():
    """One case per command: the first case of each tool, in the order of the registry."""
    seen, out = set(), []
    for c in CASES:
        if not getattr(c, "traced", True) or c.tool in seen or c.family == "agent trial":
            continue
        seen.add(c.tool)
        out.append(c)
    return out


def is_data_path(path, call):
    if path.startswith("pipe:"):
        # Pipes carry data between the steps of a command. A close of a pipe cannot really fail.
        return call not in ("close", "fsync", "fdatasync", "ftruncate")
    return path.startswith(DATA_ROOTS) and ".strace.log" not in path


def data_points(trace):
    """Return {syscall: sorted per-process call numbers that touched data} from a good run's trace."""
    counters, hits, examples = {}, {}, {}
    for line in trace.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        pid, call, rest = m.groups()
        if call not in ERRNOS:
            continue
        key = (pid, call)
        counters[key] = counters.get(key, 0) + 1
        n = counters[key]
        data = False
        if call in ("openat",):
            # openat(AT_FDCWD<...>, "name", flags) = 3</full/path>
            r = re.search(r"= (\d+)<([^>]*)>\s*$", rest)
            data = bool(r) and is_data_path(r.group(2), call)
        elif call.startswith("rename"):
            data = rc.WORKROOT in rest or "/small/" in rest
        else:
            f = FD_ARG.match(rest)
            if f:
                fd, path = f.groups()
                if call in ("write", "writev") and fd == "2":
                    data = False   # messages to stderr are not the command's data
                else:
                    data = is_data_path(path, call)
        if data:
            hits.setdefault(call, set()).add(n)
            examples.setdefault((call, n), line[:300])
    chosen = {}
    for call, ns in hits.items():
        ns = sorted(ns)
        pick = sorted({ns[0], ns[len(ns) // 2], ns[-1]})
        chosen[call] = pick[:POINTS_PER_CALL]
    return chosen, examples


def sweep_case(case, server, repeats=5):
    rec = {"case": case.id, "tool": case.tool, "family": case.family, "command": case.command,
           "label": case.label, "promise": case.promise, "repeats": repeats,
           "version": core.sh("{ %s; } 2>&1" % case.version),
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "status": "ok", "problems": [], "points": []}
    import shutil as _sh
    missing = [p for p in case.programs() if not _sh.which(p)]
    if missing:
        rec["status"] = "not applicable"
        rec["problems"] = ["not installed here: " + ", ".join(missing)]
        return rec
    if case.prepare:
        rec["prepared"] = case.prepare(rc.CACHE)
    c = copy.copy(case)
    c.extra_calls = READS
    # Rule 1: good runs first, traced the same way as the fault runs (reads included).
    good = []
    for _ in range(repeats):
        g = rc.one_run(c, server, False, keep_trace=False, damage_check=True)
        good.append(g)
        if g["timed_out"] or g["exit_code"] != 0 or g["checker"]["done"] is not True or not g["exit_agrees"]:
            rec["problems"].append("good run failed: exit %s, checker %s" % (g["exit_code"], g["checker"]))
        if not g["checker_selftest"]["ok"]:
            rec["problems"].append("checker did not notice the damaged result")
    rec["good_runs"] = [{k: g[k] for k in ("exit_code", "duration_s", "checker")} for g in good]
    if rec["problems"]:
        rec["status"] = "broken test"
        return rec
    # One more good run whose trace we read to choose the points.
    ctx_case = copy.copy(c)
    mapping = _map_run(ctx_case, server)
    points, examples = data_points(mapping)
    rec["calls_on_data"] = {k: v for k, v in sorted(points.items())}
    for call in sorted(points):
        for n in points[call]:
            for errno in ERRNOS[call]:
                f = Inject(call, errno, n)
                pc = copy.copy(c)
                pc.fault = f
                pc.extra_calls = sorted(set(READS + [call]))
                runs = [rc.one_run(pc, server, True, keep_trace=False) for _ in range(repeats)]
                counts = {}
                for r in runs:
                    counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
                point = {"call": call, "errno": errno, "when": n, "verdicts": counts,
                         "target_in_good_run": examples.get((call, n)),
                         "runs": [_short(r) for r in runs]}
                lies = [r for r in runs if r["verdict"] in ("Silent lie", "Quiet lie")]
                if lies:
                    # Rule 10: keep the full trace of one lying run.
                    again = rc.one_run(pc, server, True, keep_trace=True)
                    point["lie_example"] = again
                rec["points"].append(point)
                print("    %s %s #%d: %s" % (call, errno, n, counts), file=sys.stderr, flush=True)
    rec["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return rec


def _short(r):
    keep = ("exit_code", "strace_exit", "exit_agrees", "timed_out", "duration_s", "verdict",
            "printed_message", "fault_proven", "fault_evidence", "checker", "stderr", "signal")
    return {k: r.get(k) for k in keep}


def _map_run(case, server):
    """A good run with the trace returned as text (not packed), to choose the points."""
    ctx = rc.Ctx(case, server)
    try:
        case.setup(ctx)
        command = ctx.render(case.command)
        run = core.run_traced(command, ctx.dir, env=ctx.env, time_limit=case.time_limit,
                              shell=case.shell, extra_calls=READS)
        return run["_trace"]
    finally:
        if getattr(case, "teardown", None):
            case.teardown(ctx)
        core.remove_run_dir(ctx.dir, rc.WORKROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    cases = sweep_cases()
    if args.list:
        for c in cases:
            print(c.id)
        return 0
    if os.getuid() == 0:
        print("refusing to run as root (METHOD.md rule 8)", file=sys.stderr)
        return 2
    by_id = {c.id: c for c in CASES}
    selected = cases if args.all else [by_id[i] for i in args.ids]
    os.makedirs(rc.WORKROOT, exist_ok=True)
    os.makedirs(rc.CACHE, exist_ok=True)
    env = core.environment()
    recorder = core.recorder_selftest(rc.WORKROOT)
    server = LocalServer()
    failures = 0
    for case in selected:
        print("sweeping %s ..." % case.id, file=sys.stderr, flush=True)
        try:
            rec = sweep_case(case, server, args.repeats)
        except Exception:
            rec = {"case": case.id, "status": "error", "problems": [traceback.format_exc()]}
            failures += 1
        rec["environment"] = env
        rec["recorder_selftest"] = recorder
        path = os.path.join(args.out, case.id + ".json")
        with open(path + ".tmp", "w") as f:
            json.dump(rec, f, indent=1, sort_keys=True)
        os.replace(path + ".tmp", path)
        lies = sum(1 for p in rec.get("points", []) if any(k in p["verdicts"] for k in ("Silent lie", "Quiet lie")))
        print("  %s: %s, %d points, %d with lies" % (case.id, rec.get("status"), len(rec.get("points", [])), lies),
              file=sys.stderr, flush=True)
    server.stop()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
