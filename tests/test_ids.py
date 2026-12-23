"""Case ids name files in data/raw, so they must stay apart on file systems that ignore case (macOS, Windows)."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "breaker"))


class Ids(unittest.TestCase):
    def test_ids_differ_without_case(self):
        import registry
        seen = {}
        for c in registry.CASES:
            low = c.id.lower()
            self.assertNotIn(low, seen, "%s and %s differ only by capital letters" % (c.id, seen.get(low)))
            seen[low] = c.id

    def test_raw_file_names_differ_without_case(self):
        for env in os.listdir(os.path.join(ROOT, "data", "raw")):
            d = os.path.join(ROOT, "data", "raw", env)
            if not os.path.isdir(d):
                continue
            names = [n.lower() for n in os.listdir(d)]
            self.assertEqual(len(names), len(set(names)), env)


if __name__ == "__main__":
    unittest.main()
