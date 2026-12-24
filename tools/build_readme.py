#!/usr/bin/env python3
"""Fill the numbers and tables in README.md from data/commands.json.

Markers look like <!--n:key-->value<!--/--> for one number and
<!--table:key-->...<!--/table--> for a table. Nothing between markers is
typed by hand.

    python3 tools/build_readme.py          rewrite README.md
    python3 tools/build_readme.py --check  exit 1 if README.md is out of date
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIES = ("Silent lie", "Quiet lie")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_data import shown  # noqa: E402


def load():
    return json.load(open(os.path.join(ROOT, "data", "commands.json")))


def md(s):
    return s.replace("|", "\\|")


def best_cure(e):
    works = [c for c in e["cures"] if c["works"]]
    c = works[0] if works else None
    if not c:
        return "no short check found yet"
    return "`%s`: caught %d of %d, false alarms %d of %d%s" % (
        md(c["label"]), c["caught"], c["under_fault"], c["false_alarms"], c["good_runs"],
        ". " + md(e["check_note"]) if e.get("check_note") else "")


def hook_numbers():
    p = os.path.join(ROOT, "data", "hook-rate.json")
    if not os.path.exists(p):
        return {"hook_corpus": "?", "hook_spoke": "?"}
    h = json.load(open(p))
    return {"hook_corpus": "{:,}".format(h["corpus"]["commands"]), "hook_spoke": h["spoke"]}


def sweep_doc():
    p = os.path.join(ROOT, "data", "sweep.json")
    return json.load(open(p)) if os.path.exists(p) else None


def sweep_numbers():
    d = sweep_doc()
    if not d:
        return {k: "?" for k in ("sweep_commands", "sweep_points", "sweep_runs", "sweep_lying", "sweep_lying_points")}
    s = d["summary"]
    return {"sweep_commands": s["commands"], "sweep_points": s["points"], "sweep_runs": "{:,}".format(s["runs"]),
            "sweep_lying": s["commands_with_lies"], "sweep_lying_points": s["points_with_lies"]}


CALL_WORDS = {"write": "a write", "writev": "a write", "pwrite64": "a write", "read": "a read", "readv": "a read",
              "pread64": "a read", "close": "closing a file", "fsync": "fsync", "openat": "opening a file",
              "copy_file_range": "a copy", "sendfile": "a copy", "splice": "a copy", "rename": "a rename",
              "ftruncate": "truncating a file"}


def sweep_table(doc):
    d = sweep_doc()
    if not d:
        return "(the sweep has not run yet)"
    main_lies = {(e["id"], e["env"]) for e in doc["entries"] if e["result"] in LIES}
    sys.path.insert(0, os.path.join(ROOT, "breaker"))
    import registry  # noqa: E402  (to say which shell ran a command)
    rows = ["| Command | Said 0 when this one call failed | Also lies in the main tests |", "| --- | --- | --- |"]
    for c in d["commands"]:
        if not c["lying_points"]:
            continue
        kinds = []
        for p in c["points_detail"]:
            if p["result"] in LIES:
                k = "%s (%s)" % (CALL_WORDS.get(p["call"], p["call"]), p["errno"])
                if k not in kinds:
                    kinds.append(k)
        case = registry.BY_ID.get(c["id"])
        text = shown({"command": c["command"]})
        if case is not None and case.shell != "bash":
            text += "   (run by %s)" % case.shell
        rows.append("| `%s` | %s | %s |" % (md(text), ", ".join(kinds),
                                           "yes" if (c["id"], c["env"]) in main_lies else "no"))
    return "\n".join(rows)


def trial_numbers():
    p = os.path.join(ROOT, "data", "agent-trial.json")
    if not os.path.exists(p):
        return {k: "?" for k in ("trial_with", "trial_with_of", "trial_without", "trial_without_of", "trial_without_said0", "trial_without_broken")}
    s = json.load(open(p))["summary"]
    return {"trial_with": s["with"]["caught"], "trial_with_of": s["with"]["scripts"],
            "trial_without": s["without"]["caught"], "trial_without_of": s["without"]["scripts"],
            "trial_without_said0": s["without"]["said_0"], "trial_without_broken": s["without"]["fails_with_no_fault"]}


def from_zero_numbers():
    p = os.path.join(ROOT, "data", "from-zero", "picked.json")
    if not os.path.exists(p) or "still_lie" not in json.load(open(p)):
        return {"from_zero": "?"}
    out = {"from_zero": json.load(open(p))["still_lie"]}
    p2 = os.path.join(ROOT, "data", "from-zero", "picked-2.json")
    if os.path.exists(p2):
        out["from_zero_2"] = json.load(open(p2)).get("still_lie", "?")
    return out


def numbers(doc):
    s = doc["summary"]
    entries = doc["entries"]
    lies = [e for e in entries if e["result"] in LIES]
    return {
        "cases": "{:,}".format(s["cases"]), "commands": s["commands"], "tools": s["tools"],
        "runs": "{:,}".format(s["runs"]), "lying_cases": s["lying_cases"], "honest_cases": s["honest_cases"],
        "lying_commands": s["lying_commands"], "honest_commands": s["honest_commands"], "other_commands": s["other_commands"],
        # A lying command counts as cured when, on some system where it lied, a check caught it with no false alarm.
        "lying_commands_cured": len({(e["tool"], e["command"]) for e in lies if any(c.get("works") for c in e["cures"])}),
        "cures_working": s["cures_working"], "cures_tested": s["cures_tested"],
        "lie_runs": sum(e["lies"] for e in lies),
        "lie_runs_of": sum(e["runs"] for e in lies),
        "documented": sum(1 for e in lies if e["documented"] == "documented"),
        "systems": ", ".join(s["systems"]),
        **hook_numbers(),
        **sweep_numbers(),
        **trial_numbers(),
        **from_zero_numbers(),
    }


SYS = {"ubuntu": "Ubuntu", "debian": "Debian", "alpine": "Alpine", "macos": "macOS", "runner": "Ubuntu on a GitHub machine"}


# Faults that happen in ordinary work come first; a full disk next; the HTTP edge case last.
FAULT_ORDER = ["http-404", "http-403", "http-429", "http-500", "step-fails", "input-cut", "input-byte-changed", "http-cut",
               "dev-full", "disk-full", "disk-full-middle", "read-only-dir", "file-size-limit", "open-files-limit",
               "http-cut-no-length", "http-login-page", "bad-command", "program-dies"]


def grouped(doc, lies):
    """One row per command and fault; the systems side by side."""
    rows = {}
    order = {f: i for i, f in enumerate(FAULT_ORDER)}
    for e in sorted(doc["entries"], key=lambda x: (order.get(x["fault"], 50), x["family"], x["id"])):
        if (e["result"] in LIES) != lies:
            continue
        rows.setdefault((e["shown"], e["fault"]), []).append(e)
    return rows


def lies_table(doc):
    rows = ["| Command | What broke | What happened | Said 0 | A check that works |",
            "| --- | --- | --- | --- | --- |"]
    for (shown, _), es in grouped(doc, True).items():
        e = es[0]
        said = "; ".join("%s %d of %d" % (SYS.get(x["env"], x["env"]), x["lies"], x["runs"]) for x in es)
        rows.append("| `%s` | %s | %s | %s | %s |" % (
            md(shown), md(e["fault_description"].rstrip(".")),
            md(e.get("short") or first_sentence(e.get("what_happened") or e["result"])),
            said, best_cure(e)))
    return "\n".join(rows)


def first_sentence(text):
    m = re.match(r"(.+?\.)(\s|$)", text)
    return m.group(1) if m else text


def honest_table(doc):
    rows = ["| Command | What broke | Result |", "| --- | --- | --- |"]
    lying_keys = set(grouped(doc, True))
    for key, es in grouped(doc, False).items():
        res = "; ".join(
            ("%s: %s in %d of %d runs" % (SYS.get(x["env"], x["env"]), x["result"].lower(),
                                          x["counts"].get(x["result"], 0), x["runs"]))
            if x["result"] != "Not a test" else
            ("%s: not a test (the fault could not be made to happen there)" % SYS.get(x["env"], x["env"]))
            for x in es)
        if key in lying_keys:
            res += " (said 0 on another system, see above)"
        rows.append("| `%s` | %s | %s |" % (md(key[0]), md(es[0]["fault_description"].rstrip(".")), res))
    return "\n".join(rows)


def render(text, doc):
    nums = numbers(doc)
    tables = {"lies": lies_table(doc), "honest": honest_table(doc), "sweep": sweep_table(doc)}

    def num(m):
        return "<!--n:%s-->%s<!--/-->" % (m.group(1), nums[m.group(1)])

    def tab(m):
        return "<!--table:%s-->\n%s\n<!--/table-->" % (m.group(1), tables[m.group(1)])

    text = re.sub(r"<!--n:(\w+)-->.*?<!--/-->", num, text)
    text = re.sub(r"<!--table:(\w+)-->.*?<!--/table-->", tab, text, flags=re.S)
    return text


FILES = ["README.md", os.path.join("release", "NOTES.md")]


def main():
    doc = load()
    bad = 0
    for rel in FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        old = open(path).read()
        new = render(old, doc)
        if "--check" in sys.argv:
            if new != old:
                print("%s is out of date: run python3 tools/build_readme.py" % rel)
                bad = 1
            continue
        open(path, "w").write(new)
    return bad


if __name__ == "__main__":
    sys.exit(main())
