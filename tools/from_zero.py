#!/usr/bin/env python3
"""Pick lies at random to repeat from zero (finished-means rule: 20 of them).

    python3 tools/from_zero.py pick 20 SEED [NAME]   # writes data/from-zero/NAME (default picked.json)
    python3 tools/from_zero.py score DIR [NAME]      # compares fresh raw records in DIR/<env>/

"From zero" means: a new GitHub machine, a fresh clone, the system image built
again from its Dockerfile, and the case run with no earlier record. The seed is
written down before the runs, so anyone can check that the pick was not chosen
after seeing the results.
"""

import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_data import LIES, headline  # noqa: E402

OUT = os.path.join(ROOT, "data", "from-zero")


def lies():
    d = json.load(open(os.path.join(ROOT, "data", "commands.json")))
    return sorted((e["id"], e["env"]) for e in d["entries"] if e["result"] in LIES)


def pick(n, seed, name="picked.json"):
    pool = lies()
    chosen = random.Random(seed).sample(pool, n)
    os.makedirs(OUT, exist_ok=True)
    doc = {"seed": seed, "pool_size": len(pool), "picked": [{"id": i, "env": e} for i, e in chosen],
           "how": "random.Random(seed).sample(sorted list of (id, env) pairs whose result is a lie), " +
                  "from data/commands.json at the commit that added this file"}
    json.dump(doc, open(os.path.join(OUT, name), "w"), indent=2)
    for env in sorted({e for _, e in chosen}):
        print(env, " ".join(i for i, e in chosen if e == env))


def score(raw_dir, name="picked.json"):
    doc = json.load(open(os.path.join(OUT, name)))
    old = {(e["id"], e["env"]): e for e in json.load(open(os.path.join(ROOT, "data", "commands.json")))["entries"]}
    rows, same = [], 0
    for p in doc["picked"]:
        f = os.path.join(raw_dir, p["env"], p["id"] + ".json")
        if not os.path.exists(f):
            rows.append({**p, "before": old[(p["id"], p["env"])]["result"], "again": "missing"})
            continue
        rec = json.load(open(f))
        c = rec.get("verdict_counts", {})
        again = headline(c) if rec.get("status") == "ok" else "Broken test"
        lied = sum(c.get(v, 0) for v in LIES)
        before = old[(p["id"], p["env"])]["result"]
        ok = again in LIES
        same += ok
        rows.append({**p, "before": before, "again": again, "lied": "%d of %d" % (lied, rec.get("repeats", 0)),
                     "still_lies": ok, "image_id": rec.get("environment", {}).get("image_id"),
                     "runner": rec.get("environment", {}).get("runner")})
    doc["results"] = rows
    doc["still_lie"] = "%d of %d" % (same, len(rows))
    json.dump(doc, open(os.path.join(OUT, name), "w"), indent=2)
    print(doc["still_lie"])
    for r in rows:
        print(r["env"], r["id"], r["before"], "->", r["again"], r.get("lied", ""))


if __name__ == "__main__":
    if sys.argv[1] == "pick":
        pick(int(sys.argv[2]), sys.argv[3], *sys.argv[4:5])
    else:
        score(sys.argv[2], *sys.argv[3:4])
