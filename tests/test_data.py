"""Checks the published data against its schema and against the raw records.

Run: python3 -m unittest discover -s tests
"""

import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool,
         "null": type(None), "number": (int, float)}


def validate(value, schema, path="$"):
    """A small JSON Schema checker: type, required, properties, items, enum, pattern, minimum."""
    errors = []
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = any(isinstance(value, TYPES[x]) and not (x == "integer" and isinstance(value, bool)) for x in types)
        if not ok:
            return ["%s: expected %s, got %r" % (path, t, type(value).__name__)]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: %r not in %r" % (path, value, schema["enum"]))
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        errors.append("%s: %r does not match %s" % (path, value, schema["pattern"]))
    if isinstance(value, int) and "minimum" in schema and value < schema["minimum"]:
        errors.append("%s: %r below minimum" % (path, value))
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errors.append("%s: missing %s" % (path, k))
        for k, sub in schema.get("properties", {}).items():
            if k in value:
                errors += validate(value[k], sub, path + "." + k)
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += validate(item, schema["items"], "%s[%d]" % (path, i))
    return errors


class Data(unittest.TestCase):
    def setUp(self):
        p = os.path.join(ROOT, "data", "commands.json")
        if not os.path.exists(p):
            self.skipTest("no data built yet")
        self.doc = json.load(open(p))
        self.schema = json.load(open(os.path.join(ROOT, "data", "schema.json")))

    def test_schema(self):
        errors = validate(self.doc, self.schema)
        self.assertEqual(errors, [], "\n".join(errors[:20]))

    def test_validator_can_say_no(self):
        bad = json.loads(json.dumps(self.doc))
        if bad["entries"]:
            bad["entries"][0]["result"] = "Probably fine"
            del bad["entries"][0]["repeat"]
            self.assertGreaterEqual(len(validate(bad, self.schema)), 2)

    def test_numbers_match_raw(self):
        for e in self.doc["entries"]:
            raw = json.load(open(os.path.join(ROOT, e["raw"])))
            counts = raw.get("verdict_counts", {})
            self.assertEqual(e["counts"], counts, e["id"])
            self.assertEqual(e["lies"], counts.get("Silent lie", 0) + counts.get("Quiet lie", 0), e["id"])

    def test_every_published_lie_meets_the_rules(self):
        for e in self.doc["entries"]:
            if e["result"] not in ("Silent lie", "Quiet lie"):
                continue
            raw = json.load(open(os.path.join(ROOT, e["raw"])))
            self.assertEqual(raw["status"], "ok", e["id"])
            good = raw["good_runs"]
            self.assertGreaterEqual(len(good), 5, e["id"])
            for g in good:
                self.assertEqual(g["exit_code"], 0, e["id"])
                self.assertTrue(g["checker"]["done"], e["id"])
                self.assertTrue(g["checker_selftest"]["ok"], e["id"])
            lies = [r for r in raw["fault_runs"] if r["verdict"] in ("Silent lie", "Quiet lie")]
            for r in lies:
                self.assertTrue(r["fault_proven"], e["id"])
                self.assertTrue(r["fault_evidence"], e["id"])
                self.assertTrue(r["exit_agrees"], e["id"])
                if r.get("traced", True):
                    self.assertIn("strace_gz_b64", r, e["id"])
            self.assertTrue(all(x["ok"] for x in raw["recorder_selftest"]), e["id"])
            self.assertNotEqual(raw["environment"]["uid"], 0, e["id"])
            self.assertTrue(e["documented"] in ("documented", "not documented"),
                            "%s: every lie must say if it is documented (data/notes.json)" % e["id"])


if __name__ == "__main__":
    unittest.main()
