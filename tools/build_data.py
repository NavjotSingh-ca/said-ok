#!/usr/bin/env python3
"""Build data/commands.json and data/commands.csv from the raw records.

Every number in the README and on the site comes from the files this script
writes. Nothing is typed by hand.

    python3 tools/build_data.py
"""

import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
NOTES = os.path.join(ROOT, "data", "notes.json")

SEVERITY = ["Silent lie", "Quiet lie", "Hung", "False alarm", "Honest", "Survived"]
LIES = ("Silent lie", "Quiet lie")


def headline(counts):
    for v in SEVERITY:
        if counts.get(v):
            return v
    return "Not a test"


def first(lst, pred):
    for x in lst:
        if pred(x):
            return x
    return None


def shown(rec):
    """The command as a person would write it: placeholders filled with plain names."""
    if rec.get("label"):
        return rec["label"]
    out = rec.get("out") or "out.txt"
    if out == "out":
        out = "out.txt"
    text = rec.get("command", "").replace("{out}", out).replace("{url}", "URL")
    # Other placeholders get a plain name a person would write.
    names = {"db": "mydb", "file": "data.txt", "outdir": "dest", "repo": "repo", "remote": "origin",
             "clone": "repo", "src": "origin", "sock": "/tmp/redis.sock"}
    return re.sub(r"\{(\w+)\}", lambda m: names.get(m.group(1), m.group(1)), text)


TIMING_FAULTS = ("http-cut", "http-cut-no-length")


def enough_repeats(rec):
    """METHOD.md rule 5: at least 5 runs, at least 30 when timing can play a part."""
    need = 30 if rec.get("fault", {}).get("id") in TIMING_FAULTS else 5
    return len(rec.get("fault_runs", [])) >= need and len(rec.get("good_runs", [])) >= 5


def entry(env, rec, notes):
    counts = rec.get("verdict_counts", {})
    valid = sum(n for v, n in counts.items() if v != "Not a test")
    lies = sum(counts.get(v, 0) for v in LIES)
    result = headline(counts)
    e = rec.get("environment", {})
    runs = rec.get("fault_runs", [])
    ex = first(runs, lambda r: r.get("verdict") == result) or (runs[0] if runs else None)
    # A note can be for one system ("id@alpine") or for every system ("id").
    note = notes.get("%s@%s" % (rec["case"], env)) or notes.get(rec["case"], {})
    out = {
        "id": rec["case"],
        "env": env,
        "tool": rec.get("tool"),
        "family": rec.get("family"),
        "command": rec.get("command"),
        "shown": shown(rec),
        "promise": rec.get("promise"),
        "promise_url": rec.get("promise_url"),
        "fault": rec.get("fault", {}).get("id"),
        "fault_description": rec.get("fault", {}).get("description"),
        "status": rec.get("status"),
        "result": result,
        "lies": lies,
        "runs": valid,
        "not_a_test": counts.get("Not a test", 0),
        "counts": counts,
        "good_runs_passed": len(rec.get("good_runs", [])),
        "checker_selftests_passed": sum(1 for g in rec.get("good_runs", []) if g.get("checker_selftest", {}).get("ok")),
        "documented": note.get("documented") if lies else None,
        "documented_where": note.get("where") if lies else None,
        "what_happened": note.get("what_happened"),
        "short": note.get("short"),
        "check_note": note.get("check_note") if lies else None,
        "cures": [{k: c[k] for k in ("label", "kind", "command", "caught", "under_fault",
                                      "false_alarms", "good_runs", "works")}
                  for c in rec.get("cures", [])],
        "versions": {
            "tool": rec.get("version"),
            "os": e.get("os"), "os_id": e.get("os_id"), "kernel": e.get("kernel"),
            "arch": e.get("arch"), "bash": e.get("bash"), "strace": e.get("strace"),
            "image": e.get("image"), "image_id": e.get("image_id"),
            "base_image": e.get("base_digest"), "uid": e.get("uid"), "locale": e.get("locale"),
            "runner": e.get("runner"),
        },
        "example": None if not ex else {
            "exit_code": ex["exit_code"], "verdict": ex.get("verdict"),
            "stderr": ex["stderr"][:400], "checker": ex["checker"]["detail"],
            "proof": (ex.get("fault_evidence") or [""])[0][:300],
        },
        "repeat": "./break run %s --env %s" % (rec["case"], env),
        "raw": "data/raw/%s/%s.json" % (env, rec["case"]),
        "tested": rec.get("finished") or rec.get("started"),
    }
    return out


def build():
    notes = json.load(open(NOTES)) if os.path.exists(NOTES) else {}
    entries = []
    skipped, broken = [], []
    for env in sorted(os.listdir(RAW)) if os.path.isdir(RAW) else []:
        d = os.path.join(RAW, env)
        for name in sorted(os.listdir(d)):
            if name.endswith(".json"):
                rec = json.load(open(os.path.join(d, name)))
                if rec.get("status") == "not applicable" or rec.get("family") == "agent trial":
                    continue
                need = 30 if rec.get("fault", {}).get("id") in TIMING_FAULTS else 5
                if rec.get("repeats", 0) < need or (rec.get("status") == "ok" and not enough_repeats(rec)):
                    # trial runs with fewer repeats are never published
                    skipped.append("%s/%s" % (env, rec["case"]))
                    continue
                if rec.get("status") != "ok":
                    # METHOD.md: when a rule fails the case is broken, and nothing is published for it.
                    broken.append("%s/%s" % (env, rec["case"]))
                    continue
                e = entry(env, rec, notes)
                if e["family"] == "security" and e["lies"]:
                    # Project rule: a security tool that says "verified" when it was not is not
                    # published. It goes to a private note and a draft report for its maker first.
                    print("PRIVATE: security lie in %s/%s, not published" % (env, rec["case"]), file=sys.stderr)
                    continue
                entries.append(e)
    order = {v: i for i, v in enumerate(SEVERITY + ["Not a test"])}
    entries.sort(key=lambda x: (order.get(x["result"], 99), -x["lies"], x["id"], x["env"]))
    results = {}
    for x in entries:
        if x["runs"]:       # "Not a test" is no result
            results.setdefault((x["tool"], x["command"]), set()).add(x["result"])
    summary = {
        "cases": len(entries),
        "commands": len(results),
        "tools": len({t for t, _ in results}),
        "faults": len({x["fault"] for x in entries}),
        "systems": sorted({x["versions"]["os"] for x in entries}),
        "runs": sum(x["runs"] for x in entries),
        "lying_cases": sum(1 for x in entries if x["result"] in LIES),
        "honest_cases": sum(1 for x in entries if x["result"] == "Honest"),
        "lying_commands": len({(x["tool"], x["command"]) for x in entries if x["result"] in LIES}),
        # honest in every test, on every system; the rest neither lied nor failed cleanly (they hung, or worked around the fault)
        "honest_commands": sum(1 for r in results.values() if r == {"Honest"}),
        "other_commands": sum(1 for r in results.values() if r != {"Honest"} and not r & set(LIES)),
        "cures_tested": sum(len(x["cures"]) for x in entries),
        "cures_working": sum(1 for x in entries for c in x["cures"] if c["works"]),
    }
    if skipped:
        print("not published (too few repeats, a trial run?): %s" % ", ".join(skipped), file=sys.stderr)
    if broken:
        print("not published (broken test): %s" % ", ".join(broken), file=sys.stderr)
    doc = {"about": "Said OK results. Data is CC0. See METHOD.md for what each word means.",
           "schema": "data/schema.json", "summary": summary, "entries": entries}
    with open(os.path.join(ROOT, "data", "commands.json"), "w") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
        f.write("\n")
    cols = ["id", "env", "tool", "family", "command", "fault", "result", "lies", "runs",
            "not_a_test", "documented", "cure", "cure_caught", "cure_false_alarms",
            "tool_version", "os", "repeat", "raw"]
    with open(os.path.join(ROOT, "data", "commands.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for x in entries:
            c = next((c for c in x["cures"] if c["works"]), x["cures"][0] if x["cures"] else None)
            w.writerow([x["id"], x["env"], x["tool"], x["family"], x["command"], x["fault"],
                        x["result"], x["lies"], x["runs"], x["not_a_test"], x["documented"] or "",
                        c["command"] if c else "",
                        "%d of %d" % (c["caught"], c["under_fault"]) if c else "",
                        "%d of %d" % (c["false_alarms"], c["good_runs"]) if c else "",
                        x["versions"]["tool"], x["versions"]["os"], x["repeat"], x["raw"]])
    return doc


if __name__ == "__main__":
    doc = build()
    json.dump(doc["summary"], sys.stdout, indent=1)
    print()
