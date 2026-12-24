#!/usr/bin/env python3
"""Compare fresh raw records for one system with the published data.

    python3 tools/compare_results.py ubuntu [--ids FILE]

Looks only at records that differ from the ones in git (the ones just made).
Prints a short Markdown report. Exit code 1 only when a result really changed:
a command that lied stopped lying, or the other way round, in a test that
worked both times. These are listed, but are not a change:

- a lie that now prints a message, or no longer does (METHOD.md counts any
  text on standard error as a message, so an unrelated line is enough);
- a test that did not work this time (broken, not a test, not on this system);
- a case that was not published before.

--ids writes the ids of the changed cases to FILE, so that they can be run again.
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_data import LIES, enough_repeats, headline  # noqa: E402


def git(*args):
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def published():
    """The data as committed in git, not as the run just rewrote it."""
    out = git("show", "HEAD:data/commands.json")
    return {(e["id"], e["env"]): e for e in json.loads(out)["entries"]} if out else {}


def fresh(env):
    """The names of the raw records that are not the ones in git."""
    d = "data/raw/%s" % env
    names = set(git("diff", "--name-only", "--diff-filter=AM", "HEAD", "--", d).split("\n"))
    names |= set(git("ls-files", "--others", "--exclude-standard", "--", d).split("\n"))
    return sorted(n for n in names if n.endswith(".json") and os.path.dirname(n) == d)


def first_line(text):
    return ((text or "?").split("\n")[0])[:120]


def compare(prev, rec):
    """One of: changed, message, same, unusable, new; and a line for the report."""
    counts = rec.get("verdict_counts") or {}
    name = "`%s`" % rec["case"]
    if rec.get("status") != "ok" or not enough_repeats(rec) or headline(counts) == "Not a test":
        why = rec.get("status") if rec.get("status") != "ok" else ("not a test" if enough_repeats(rec) else "too few runs")
        return "unusable", "- %s: %s" % (name, why)
    result, lies = headline(counts), sum(counts.get(v, 0) for v in LIES)
    if prev is None or not prev["runs"]:
        return "new", "- %s: %s %s" % (name, result, counts)
    line = "- %s: was **%s** %s, now **%s** %s. Version then: %s. Version now: %s" % (
        name, prev["result"], prev["counts"], result, counts,
        first_line(prev["versions"].get("tool")), first_line(rec.get("version")))
    if (prev["lies"] > 0) != (lies > 0):
        return "changed", line
    if prev["result"] != result:
        return ("message" if lies else "changed"), line
    return "same", ""


TITLES = (("changed", "Changed"), ("message", "Still says 0, but the message is different (not a change)"),
          ("unusable", "The test did not work this time (nothing to compare)"), ("new", "Not published before"))


def main(env, ids_file=None):
    old = published()
    found = {k: [] for k in ("changed", "message", "unusable", "new", "same")}
    ids = []
    for path in fresh(env):
        rec = json.load(open(os.path.join(ROOT, path)))
        if "case" not in rec or rec.get("family") == "agent trial":
            continue
        kind, line = compare(old.get((rec["case"], env)), rec)
        found[kind].append(line)
        if kind == "changed":
            ids.append(rec["case"])
    print("# Repeat on %s\n" % env)
    print("%d results the same as published, %d changed.\n" % (len(found["same"]), len(found["changed"])))
    for kind, title in TITLES:
        if found[kind]:
            print("## %s\n\n%s\n" % (title, "\n".join(found[kind])))
    if ids_file:
        with open(ids_file, "w") as f:
            f.write(" ".join(ids))
    return 1 if ids else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[a.index("--ids") + 1] if "--ids" in a else None))
