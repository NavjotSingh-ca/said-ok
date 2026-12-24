#!/usr/bin/env python3
"""Write bin/programs.generated.mjs: for each program, the published cases where it is
the command's first word. The lookup tool reports what the data says about them.

    python3 tools/build_lookup.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {"./app", "f()", "set", "trap", "ANIMAL=fox", "v/bin/python", "for", "while", "seq", "yes"}
ALIAS = {"lua5.4": ["lua"], "batcat": ["bat"], "fdfind": ["fd"], "convert": ["magick"], "python3": ["python"]}


def main():
    doc = json.load(open(os.path.join(ROOT, "data", "commands.json")))
    m = {}
    for e in doc["entries"]:
        if e["status"] != "ok":
            continue
        cmd = e["command"] or ""
        words = cmd.split()
        if words and words[0] == "sudo":
            words = words[1:]
        if not words or words[0] in SKIP or any(op in cmd for op in ("|", ";", "&", "$(", "`")):
            # The command as run is a compound one; the label (as a person writes it) may still
            # start with the program, for example "bun app.js > out.txt".
            label = (e.get("shown") or "").split()
            if label and label[0] == "sudo":
                label = label[1:]
            if not label or label[0] in SKIP or label[0] in ("node", "python3") or any(op in e.get("shown", "") for op in ("|", ";", "&", "$(", "`")):
                continue
            words = label
        name = os.path.basename(words[0])
        for n in [name] + ALIAS.get(name, []):
            ids = m.setdefault(n, [])
            if e["id"] not in ids:
                ids.append(e["id"])
    out = ["// Made by tools/build_lookup.py from data/commands.json. Do not edit by hand.",
           "export const PROGRAMS = " + json.dumps({k: sorted(v) for k, v in sorted(m.items())}, indent=1) + ";", ""]
    open(os.path.join(ROOT, "bin", "programs.generated.mjs"), "w").write("\n".join(out))
    print("%d programs" % len(m))


if __name__ == "__main__":
    main()
