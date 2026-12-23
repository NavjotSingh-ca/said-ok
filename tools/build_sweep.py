#!/usr/bin/env python3
"""Build data/sweep.json from the raw sweep records in data/raw/<env>/sweep/.

The sweep (stage 5) fails one kind of system call at a time on the command's
own data. See breaker/sweep.py and METHOD.md, "The sweep".
"""

import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIES = ("Silent lie", "Quiet lie")
ORDER = {"Silent lie": 0, "Quiet lie": 1, "Hung": 2, "Not a test": 3, "False alarm": 4, "Honest": 5, "Survived": 6}


def main():
    commands, totals = [], {}
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*", "sweep", "*.json"))):
        rec = json.load(open(path))
        env = path.split(os.sep)[-3]
        if rec.get("status") != "ok" or rec.get("repeats", 0) < 5:
            continue
        points = []
        for p in rec["points"]:
            worst = min(p["verdicts"], key=lambda v: ORDER.get(v, 9))
            totals[worst] = totals.get(worst, 0) + 1
            entry = {"call": p["call"], "errno": p["errno"], "when": p["when"],
                     "verdicts": p["verdicts"], "result": worst,
                     "runs": sum(p["verdicts"].values())}
            if worst in LIES:
                ex = p.get("lie_example") or {}
                entry["lies"] = sum(n for v, n in p["verdicts"].items() if v in LIES)
                entry["target"] = p.get("target_in_good_run")
                entry["exit_code"] = ex.get("exit_code")
                entry["stderr"] = (ex.get("stderr") or "")[:300]
                entry["checker"] = (ex.get("checker") or {}).get("detail")
            points.append(entry)
        lies = [p for p in points if p["result"] in LIES]
        commands.append({
            "id": rec["case"], "env": env, "tool": rec["tool"], "command": rec.get("label") or rec["command"],
            "version": (rec.get("version") or "").splitlines()[0][:120] if rec.get("version") else "",
            "points": len(points), "lying_points": len(lies),
            "result": "lies" if lies else "no lies found",
            "points_detail": sorted(points, key=lambda p: (ORDER.get(p["result"], 9), p["call"], p["when"])),
            "raw": os.path.relpath(path, ROOT),
        })
    commands.sort(key=lambda c: (-c["lying_points"], c["env"], c["tool"]))
    out = {
        "about": "Stage 5 sweep: one kind of system call fails at a time, on the command's own data. "
                 "Each point repeated 5 times. See METHOD.md.",
        "summary": {
            "commands": len({(c["env"], c["tool"]) for c in commands}),
            "points": sum(c["points"] for c in commands),
            "runs": sum(p["runs"] for c in commands for p in c["points_detail"]),
            "commands_with_lies": len([c for c in commands if c["lying_points"]]),
            "points_with_lies": sum(c["lying_points"] for c in commands),
            "results": totals,
        },
        "commands": commands,
    }
    with open(os.path.join(ROOT, "data", "sweep.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
