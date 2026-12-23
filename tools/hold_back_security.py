#!/usr/bin/env python3
"""Remove security results that lied from a folder of raw records before it is made public.

    python3 tools/hold_back_security.py data/raw/macos

The plan says: if a security tool says "verified" when it was not, do not
publish it; tell the owner and report it to the maker privately first. On
GitHub's machines every log and branch is public, so such records are deleted
there before anything is uploaded. The owner repeats them on a private machine.
"""

import json
import os
import sys

LIES = ("Silent lie", "Quiet lie")


def main(folder):
    held = 0
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(folder, name)
        try:
            rec = json.load(open(path))
        except ValueError:
            continue
        counts = rec.get("verdict_counts") or {}
        if rec.get("family") == "security" and any(counts.get(v) for v in LIES):
            os.unlink(path)
            held += 1
    print("security results held back: %d" % held)


if __name__ == "__main__":
    main(sys.argv[1])
