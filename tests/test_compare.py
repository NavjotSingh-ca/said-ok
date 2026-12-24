"""What counts as a changed result when tests are repeated (tools/compare_results.py)."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from compare_results import compare  # noqa: E402


def rec(verdict=None, status="ok", n=5):
    r = {"case": "x--dev-full", "status": status, "version": "x 1", "fault": {"id": "dev-full"}}
    if verdict:
        r.update(verdict_counts={verdict: n}, good_runs=[{}] * n, fault_runs=[{}] * n)
    return r


def old(verdict, n=5):
    lies = n if "lie" in verdict else 0
    return {"result": verdict, "counts": {verdict: n}, "lies": lies, "runs": 0 if verdict == "Not a test" else n, "versions": {"tool": "x 1"}}


class Compare(unittest.TestCase):
    def kind(self, prev, now):
        return compare(prev, now)[0]

    def test_real_changes(self):
        self.assertEqual(self.kind(old("Honest"), rec("Silent lie")), "changed")
        self.assertEqual(self.kind(old("Quiet lie"), rec("Honest")), "changed")
        self.assertEqual(self.kind(old("Hung"), rec("Honest")), "changed")

    def test_the_two_false_alarms(self):
        # issue 1: a test that did not work before works now; issue 2: a line on stderr came or went
        self.assertEqual(self.kind(old("Not a test"), rec("Honest")), "new")
        self.assertEqual(self.kind(old("Quiet lie"), rec("Silent lie")), "message")

    def test_a_test_that_did_not_work_is_not_a_change(self):
        for r in (rec(status="broken test"), rec(status="not applicable"), rec(status="error"), rec("Not a test"), rec("Honest", n=2)):
            self.assertEqual(self.kind(old("Silent lie"), r), "unusable")

    def test_the_same(self):
        self.assertEqual(self.kind(old("Honest"), rec("Honest")), "same")


if __name__ == "__main__":
    unittest.main()
