#!/usr/bin/env python3
"""Build data/agent-trial.json from the stage 8 raw records (see tools/agent_trial/README.md)."""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "raw", "ubuntu", "trial-*.json"))):
        r = json.load(open(p))
        t = r.get("trial") or {}
        if t.get("condition") not in ("with", "without"):
            continue
        if r.get("status") == "ok":
            counts = r.get("verdict_counts", {})
            n = sum(counts.values())
            caught = counts.get("Honest", 0) + counts.get("False alarm", 0)
            outcome = "caught" if caught == n and n >= 5 else ("said 0" if any(v in counts for v in ("Silent lie", "Quiet lie")) else "unclear")
        elif r.get("status") == "broken test":
            counts, outcome = {}, "fails with no fault"
        else:
            counts, outcome = {}, "error"
        rows.append({"condition": t["condition"], "task": t["task"], "script": "breaker/" + t["script"],
                     "outcome": outcome, "verdicts": counts, "raw": os.path.relpath(p, ROOT)})
    summary = {}
    for cond in ("with", "without"):
        rs = [x for x in rows if x["condition"] == cond]
        summary[cond] = {"scripts": len(rs), "caught": sum(x["outcome"] == "caught" for x in rs),
                         "said_0": sum(x["outcome"] == "said 0" for x in rs),
                         "fails_with_no_fault": sum(x["outcome"] == "fails with no fault" for x in rs),
                         "by_task": {task: "%d of %d caught" % (sum(x["outcome"] == "caught" for x in rs if x["task"] == task),
                                                               sum(1 for x in rs if x["task"] == task))
                                     for task in sorted({x["task"] for x in rs})}}
    out = {"about": "Stage 8: scripts written by fresh AI agents with and without the Said OK lookup, run under a fault. See tools/agent_trial/README.md.",
           "summary": summary, "scripts": rows}
    json.dump(out, open(os.path.join(ROOT, "data", "agent-trial.json"), "w"), indent=1, sort_keys=True)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
