#!/usr/bin/env python3
"""Compare fresh raw records for one system with the published data.

    python3 tools/compare_results.py ubuntu

Prints a short Markdown report. Exit code 1 when a published result changed:
the headline verdict is different, or a command that lied stopped lying, or
the other way round. Exit code 0 otherwise.
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_data import LIES, headline  # noqa: E402


def published():
    """The data as committed in git, not as the run just rewrote it."""
    out = subprocess.run(["git", "-C", ROOT, "show", "HEAD:data/commands.json"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        return {}
    return {(e["id"], e["env"]): e for e in json.loads(out.stdout)["entries"]}


def main(env):
    old = published()
    d = os.path.join(ROOT, "data", "raw", env)
    changed, new, same = [], [], 0
    for name in sorted(os.listdir(d)):
        if not name.endswith(".json"):
            continue
        rec = json.load(open(os.path.join(d, name)))
        counts = rec.get("verdict_counts", {})
        result = headline(counts) if rec.get("status") == "ok" else "Broken test"
        lies = sum(counts.get(v, 0) for v in LIES)
        prev = old.get((rec["case"], env))
        if prev is None:
            new.append("- `%s`: %s (%s), not published for %s before" % (rec["case"], result, counts, env))
        elif prev["result"] != result or (prev["lies"] > 0) != (lies > 0):
            changed.append("- `%s`: was **%s** %s, now **%s** %s. Tool: %s" % (
                rec["case"], prev["result"], prev["counts"], result, counts, rec.get("version", "?")))
        else:
            same += 1
    print("# Repeat on %s\n" % env)
    print("%d results the same as published.\n" % same)
    if changed:
        print("## Changed\n\n" + "\n".join(changed) + "\n")
    if new:
        print("## New\n\n" + "\n".join(new) + "\n")
    print("Raw records are attached to the workflow run as an artifact.")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
