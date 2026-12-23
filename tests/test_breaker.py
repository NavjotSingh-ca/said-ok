"""Tests for the breaker's own logic. Run: python3 -m unittest discover -s tests"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "breaker"))

import core  # noqa: E402
import faults  # noqa: E402


class Verdicts(unittest.TestCase):
    def d(self, **kw):
        base = dict(timed_out=False, fault_proven=True, exit_agrees=True, done=False,
                    exit_code=0, printed=False)
        base.update(kw)
        return core.decide(**base)

    def test_table(self):
        self.assertEqual(self.d(), "Silent lie")
        self.assertEqual(self.d(printed=True), "Quiet lie")
        self.assertEqual(self.d(exit_code=1), "Honest")
        self.assertEqual(self.d(done=True), "Survived")
        self.assertEqual(self.d(done=True, exit_code=3), "False alarm")
        self.assertEqual(self.d(timed_out=True), "Hung")

    def test_no_proof_is_not_a_test(self):
        self.assertEqual(self.d(fault_proven=False), "Not a test")
        self.assertEqual(self.d(done=None), "Not a test")
        self.assertEqual(self.d(exit_agrees=False), "Not a test")

    def test_hung_comes_first(self):
        self.assertEqual(self.d(timed_out=True, fault_proven=False), "Hung")


class StraceParsing(unittest.TestCase):
    TRACE = "\n".join([
        '10  execve("/usr/bin/bash", ["bash"], 0x0) = 0',
        '11  execve("/usr/bin/cat", ["cat"], 0x0 <unfinished ...>',
        '12  execve("/usr/bin/gzip", ["gzip"], 0x0) = 0',
        '11  <... execve resumed>) = 0',
        '11  openat(AT_FDCWD</w>, "data.txt", O_RDONLY) = -1 ENOENT (No such file or directory)',
        '12  write(1</dev/full>, "x", 1) = -1 ENOSPC (No space left on device)',
        '11  +++ exited with 1 +++',
        '12  +++ killed by SIGPIPE +++',
        '10  +++ exited with 0 +++',
    ])

    def test_main_exit(self):
        self.assertEqual(core.strace_main_exit(self.TRACE), 0)

    def test_programs_and_exits(self):
        self.assertEqual(core.pid_programs(self.TRACE)["11"], "cat")
        self.assertEqual(core.pids_exits(self.TRACE), {"11": 1, "12": 141, "10": 0})

    def test_dev_full_proof(self):
        ok, ev = faults.DevFull().proof(None, {"_trace": self.TRACE})
        self.assertTrue(ok)
        self.assertIn("ENOSPC", ev[0])

    def test_step_proof(self):
        f = faults.StepFails("cat", "missing", lambda c: None, r'^\d+\s+openat\(.*"data\.txt".*= -1 ENOENT.*$')
        ok, ev = f.proof(None, {"_trace": self.TRACE})
        self.assertTrue(ok)
        f2 = faults.StepFails("gzip", "exists", lambda c: None)
        ok2, _ = f2.proof(None, {"_trace": self.TRACE})
        self.assertTrue(ok2)   # gzip pid 12 ended by a signal: non-zero

    def test_no_proof_without_the_line(self):
        ok, _ = faults.DevFull().proof(None, {"_trace": "10  +++ exited with 0 +++"})
        self.assertFalse(ok)


class SplitLines(unittest.TestCase):
    def test_join_resumed(self):
        t = "\n".join([
            '7  openat(AT_FDCWD</w>, "data.txt", O_RDONLY <unfinished ...>',
            '8  write(1, "x", 1) = 1',
            '7  <... openat resumed>)             = -1 ENOENT (No such file or directory)',
            '9  execve("/usr/bin/gzip", ["gzip"], 0x7 <unfinished ...>',
            '9  <... execve resumed>)             = 0',
        ])
        joined = core.join_resumed(t)
        self.assertIn('7  openat(AT_FDCWD</w>, "data.txt", O_RDONLY)             = -1 ENOENT', joined)
        self.assertEqual(core.pid_programs(t), {"9": "gzip"})


class Messages(unittest.TestCase):
    def test_stderr_counts(self):
        self.assertTrue(core.printed_message({"stderr_bytes": 1, "stdout": ""}))

    def test_stdout_words(self):
        self.assertTrue(core.printed_message({"stderr_bytes": 0, "stdout": "Error: disk"}))
        self.assertFalse(core.printed_message({"stderr_bytes": 0, "stdout": "all good"}))


class SafeDelete(unittest.TestCase):
    """The delete helper refuses any folder that is not inside its root."""

    def test_refuses_a_sibling_folder(self):
        with tempfile.TemporaryDirectory() as base:
            root = os.path.join(base, "root")
            other = os.path.join(base, "other")
            os.mkdir(root)
            os.mkdir(other)
            with self.assertRaises(RuntimeError):
                core.remove_run_dir(other, root)
            self.assertTrue(os.path.isdir(other))

    def test_refuses_an_empty_path(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(RuntimeError):
                core.remove_run_dir("", root)

    def test_removes_a_folder_inside_root(self):
        with tempfile.TemporaryDirectory() as root:
            inner = os.path.join(root, "run-1")
            os.mkdir(inner)
            core.remove_run_dir(inner, root)
            self.assertFalse(os.path.exists(inner))


if __name__ == "__main__":
    unittest.main()
