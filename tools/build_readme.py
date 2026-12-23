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


def load():
    return json.load(open(os.path.join(ROOT, "data", "commands.json")))


def md(s):
    return s.replace("|", "\\|")


def best_cure(e):
    works = [c for c in e["cures"] if c["works"]]
    c = works[0] if works else None
    if not c:
        return "no short check found yet"
    return "`%s`: caught %d of %d, false alarms %d of %d" % (
        md(c["label"]), c["caught"], c["under_fault"], c["false_alarms"], c["good_runs"])


def numbers(doc):
    s = doc["summary"]
    entries = doc["entries"]
    lies = [e for e in entries if e["result"] in LIES]
    return {
        "cases": s["cases"], "commands": s["commands"], "tools": s["tools"],
        "runs": s["runs"], "lying_cases": s["lying_cases"], "honest_cases": s["honest_cases"],
        "lying_commands": s["lying_commands"],
        "cures_working": s["cures_working"], "cures_tested": s["cures_tested"],
        "lie_runs": sum(e["lies"] for e in lies),
        "lie_runs_of": sum(e["runs"] for e in lies),
        "documented": sum(1 for e in lies if e["documented"] == "documented"),
        "systems": ", ".join(s["systems"]),
    }


def lies_table(doc):
    rows = ["| Command | What broke | What happened | Said 0 | A check that works |",
            "| --- | --- | --- | --- | --- |"]
    for e in doc["entries"]:
        if e["result"] not in LIES:
            continue
        rows.append("| `%s` | %s | %s | %d of %d runs | %s |" % (
            md(e["shown"]),
            md(e["fault_description"].rstrip(".")),
            md(e.get("short") or first_sentence(e.get("what_happened") or e["result"])),
            e["lies"], e["runs"], best_cure(e)))
    return "\n".join(rows)


def first_sentence(text):
    m = re.match(r"(.+?\.)(\s|$)", text)
    return m.group(1) if m else text


def honest_table(doc):
    rows = ["| Command | What broke | Result |", "| --- | --- | --- |"]
    for e in doc["entries"]:
        if e["result"] in LIES:
            continue
        rows.append("| `%s` | %s | %s in %d of %d runs |" % (
            md(e["shown"]),
            md(e["fault_description"].rstrip(".")), e["result"],
            e["counts"].get(e["result"], 0), e["runs"]))
    return "\n".join(rows)


def render(text, doc):
    nums = numbers(doc)
    tables = {"lies": lies_table(doc), "honest": honest_table(doc)}

    def num(m):
        return "<!--n:%s-->%s<!--/-->" % (m.group(1), nums[m.group(1)])

    def tab(m):
        return "<!--table:%s-->\n%s\n<!--/table-->" % (m.group(1), tables[m.group(1)])

    text = re.sub(r"<!--n:(\w+)-->.*?<!--/-->", num, text)
    text = re.sub(r"<!--table:(\w+)-->.*?<!--/table-->", tab, text, flags=re.S)
    return text


def main():
    path = os.path.join(ROOT, "README.md")
    old = open(path).read()
    new = render(old, load())
    if "--check" in sys.argv:
        if new != old:
            print("README.md is out of date: run python3 tools/build_readme.py")
            return 1
        return 0
    open(path, "w").write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
