"""Test runners that find no tests. "0 tests ran" with exit code 0 belongs here.

Each test in the project writes a marker file when it runs. The checker counts
the markers: it never reads the runner's own report.

The fault is in the project, not in the command: the test file has a name the
runner does not look for, or the test was renamed so a filter no longer matches.
"""

import os
import subprocess

import faults as F
from cases import Case, Cure, write

N_TESTS = 3


class MarkersPresent:
    """Every test of the project ran: its marker file exists."""

    def __call__(self, ctx, run):
        d = os.path.join(ctx.dir, ".markers")
        got = sorted(os.listdir(d)) if os.path.isdir(d) else []
        want = ["t%d" % i for i in range(1, N_TESTS + 1)]
        missing = [w for w in want if w not in got]
        if not missing:
            return True, "all %d tests ran (their marker files exist)" % N_TESTS
        return False, "%d of %d tests ran" % (N_TESTS - len(missing), N_TESTS)

    def damage(self, ctx):
        os.unlink(os.path.join(ctx.dir, ".markers", "t2"))


def project(files):
    """Write the project's files; return a setup function."""
    def setup(ctx):
        for rel, text in files.items():
            write(os.path.join(ctx.dir, rel), text.encode())
        os.makedirs(os.path.join(ctx.dir, ".markers"), exist_ok=True)
    return setup


def renamed(old, new, replace=None):
    """The fault: a test file has a name the runner does not look for, or a test was renamed."""
    def arrange(ctx):
        a, b = os.path.join(ctx.dir, old), os.path.join(ctx.dir, new)
        if replace:
            text = open(a).read().replace(*replace)
            os.unlink(a)
            write(b, text.encode())
        else:
            os.makedirs(os.path.dirname(b), exist_ok=True)
            os.rename(a, b)

    def verify(ctx):
        ok = os.path.exists(os.path.join(ctx.dir, new)) and (replace is not None or not os.path.exists(os.path.join(ctx.dir, old)))
        return ok, ("the tests are in %s" % new) + (" (renamed in the code: %s -> %s)" % replace if replace else "")
    return arrange, verify


def tests_fault(old, new, why, replace=None):
    arrange, verify = renamed(old, new, replace)
    return F.Arranged("tests-not-found", why, arrange, verify)


PY_TESTS = '''import os
def mark(name):
    open(os.path.join(".markers", name), "w").close()

def test_one():
    mark("t1"); assert 1 + 1 == 2

def test_two():
    mark("t2"); assert "a".upper() == "A"

def test_three():
    mark("t3"); assert sorted([3, 1, 2]) == [1, 2, 3]
'''
PY_UNITTEST = '''import os, unittest
def mark(name):
    open(os.path.join(".markers", name), "w").close()

class Math(unittest.TestCase):
    def test_one(self):
        mark("t1"); self.assertEqual(1 + 1, 2)
    def test_two(self):
        mark("t2"); self.assertEqual("a".upper(), "A")
    def test_three(self):
        mark("t3"); self.assertEqual(sorted([3, 1, 2]), [1, 2, 3])
'''
JS_NODE = '''const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const mark = (n) => fs.writeFileSync(".markers/" + n, "");
test("one", () => { mark("t1"); assert.strictEqual(1 + 1, 2); });
test("two", () => { mark("t2"); assert.strictEqual("a".toUpperCase(), "A"); });
test("three", () => { mark("t3"); assert.deepStrictEqual([3, 1, 2].sort(), [1, 2, 3]); });
'''
JS_JEST = '''const fs = require("fs");
const mark = (n) => fs.writeFileSync(".markers/" + n, "");
test("one", () => { mark("t1"); expect(1 + 1).toBe(2); });
test("two", () => { mark("t2"); expect("a".toUpperCase()).toBe("A"); });
test("three", () => { mark("t3"); expect([3, 1, 2].sort()).toEqual([1, 2, 3]); });
'''
JS_VITEST = '''import { test, expect } from "vitest";
import fs from "node:fs";
const mark = (n) => fs.writeFileSync(".markers/" + n, "");
test("one", () => { mark("t1"); expect(1 + 1).toBe(2); });
test("two", () => { mark("t2"); expect("a".toUpperCase()).toBe("A"); });
test("three", () => { mark("t3"); expect([3, 1, 2].sort()).toEqual([1, 2, 3]); });
'''
JS_MOCHA = '''const assert = require("assert");
const fs = require("fs");
const mark = (n) => fs.writeFileSync(".markers/" + n, "");
it("one", () => { mark("t1"); assert.strictEqual(1 + 1, 2); });
it("two", () => { mark("t2"); assert.strictEqual("a".toUpperCase(), "A"); });
it("three", () => { mark("t3"); assert.deepStrictEqual([3, 1, 2].sort(), [1, 2, 3]); });
'''
GO_MOD = "module example.com/mathx\n\ngo 1.21\n"
GO_LIB = "package mathx\n\nfunc Add(a, b int) int { return a + b }\n"
GO_TEST = '''package mathx

import (
	"os"
	"testing"
)

func mark(n string) { os.WriteFile(".markers/"+n, nil, 0o644) }

func TestParseOne(t *testing.T)   { mark("t1"); if Add(1, 1) != 2 { t.Fatal("add") } }
func TestParseTwo(t *testing.T)   { mark("t2"); if Add(2, 2) != 4 { t.Fatal("add") } }
func TestParseThree(t *testing.T) { mark("t3"); if Add(3, 3) != 6 { t.Fatal("add") } }
'''
CARGO_TOML = '[package]\nname = "mathx"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n'
CARGO_LIB = '''pub fn add(a: i32, b: i32) -> i32 { a + b }

#[cfg(test)]
mod tests {
    use super::*;
    fn mark(n: &str) { std::fs::write(format!("../.markers/{}", n).replace("../", ""), b"").unwrap(); }
    #[test] fn parse_one() { mark("t1"); assert_eq!(add(1, 1), 2); }
    #[test] fn parse_two() { mark("t2"); assert_eq!(add(2, 2), 4); }
    #[test] fn parse_three() { mark("t3"); assert_eq!(add(3, 3), 6); }
}
'''

GO_ENV = lambda ctx: ctx.env.update({"GOCACHE": os.path.join(ctx.cache, "gocache"), "GOPATH": os.path.join(ctx.cache, "gopath"),
                                     "GOFLAGS": "-mod=mod", "GOTOOLCHAIN": "local", "GOPROXY": "off"})
CARGO_ENV = lambda ctx: ctx.env.update({"CARGO_HOME": os.path.join(ctx.cache, "cargo"), "CARGO_NET_OFFLINE": "true",
                                        "CARGO_TARGET_DIR": os.path.join(ctx.dir, "target")})
NODE_PATH_ENV = lambda ctx: ctx.env.update({"NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()})


def with_env(setup, *envs):
    def s(ctx):
        setup(ctx)
        for e in envs:
            e(ctx)
    return s


def test_cases():
    return [
        Case("pytest--tests-not-found", "pytest", "code tools", "pytest -q",
             "pytest finds and runs the tests of the project.", "https://docs.pytest.org/en/stable/explanation/goodpractices.html#test-discovery",
             tests_fault("tests/test_math.py", "tests/math_checks.py", "The test file is named math_checks.py, which pytest does not look for by default."),
             MarkersPresent(), project({"tests/test_math.py": PY_TESTS}), "pytest --version 2>&1",
             programs=["pytest"]),
        Case("python-unittest--tests-not-found", "python3", "code tools", "python3 -m unittest",
             "python -m unittest finds and runs the tests of the project.", "https://docs.python.org/3/library/unittest.html#test-discovery",
             tests_fault("test_math.py", "math_checks.py", "The test file is named math_checks.py, which unittest does not look for by default."),
             MarkersPresent(), project({"test_math.py": PY_UNITTEST}), "python3 --version",
             label="python3 -m unittest", programs=["python3"]),
        Case("node-test--tests-not-found", "node", "code tools", "node --test",
             "node --test finds and runs the test files of the project.", "https://nodejs.org/api/test.html#running-tests-from-the-command-line",
             tests_fault("test/math.test.js", "spec/math.spec.js", "The test file is spec/math.spec.js, a name node --test does not look for."),
             MarkersPresent(), project({"test/math.test.js": JS_NODE}), "node --version",
             label="node --test",
             cures=[Cure("set -o pipefail; node --test | grep '^# pass [1-9]'", "check that at least one test passed", "check")]),
        Case("jest--tests-not-found", "jest", "code tools", "jest",
             "jest finds and runs the test files of the project.", "https://jestjs.io/docs/configuration#testmatch-arraystring",
             tests_fault("math.test.js", "math.check.js", "The test file is named math.check.js, which jest does not look for."),
             MarkersPresent(), with_env(project({"math.test.js": JS_JEST, "package.json": '{"name":"m","private":true}'}), NODE_PATH_ENV),
             "jest --version"),
        Case("vitest-run--tests-not-found", "vitest", "code tools", "vitest run",
             "vitest run finds and runs the test files of the project once.", "https://vitest.dev/config/#include",
             tests_fault("math.test.mjs", "math.check.mjs", "The test file is named math.check.mjs, which vitest does not look for."),
             MarkersPresent(), with_env(project({"math.test.mjs": JS_VITEST, "package.json": '{"name":"m","private":true,"type":"module"}'}), NODE_PATH_ENV),
             "vitest --version"),
        Case("mocha--tests-not-found", "mocha", "code tools", "mocha",
             "mocha runs the test files in ./test.", "https://mochajs.org/#the-test-directory",
             tests_fault("test/math.js", "tests/math.js", "The tests are in tests/ instead of test/, where mocha looks by default."),
             MarkersPresent(), project({"test/math.js": JS_MOCHA}), "mocha --version"),
        Case("go-test--tests-not-found", "go", "code tools", "go test ./...",
             "go test runs the tests of every package.", "https://pkg.go.dev/cmd/go#hdr-Test_packages",
             tests_fault("math_test.go", "math_tests.go", "The test file is named math_tests.go; go test only reads files ending in _test.go."),
             MarkersPresent(), with_env(project({"go.mod": GO_MOD, "math.go": GO_LIB, "math_test.go": GO_TEST}), GO_ENV),
             "go version", label="go test ./...",
             time_limit=180,
             cures=[Cure("set -o pipefail; go test -v ./... | grep -- '--- PASS'", "check that at least one test passed", "check")]),
        Case("go-test-run--test-renamed", "go", "code tools", "go test -run TestParse ./...",
             "go test -run runs the tests whose names match.", "https://pkg.go.dev/cmd/go#hdr-Testing_flags",
             tests_fault("math_test.go", "math_test.go", "The tests were renamed in the code (TestParse... to TestCheck...), so the -run filter matches none.",
                         replace=("func TestParse", "func TestCheck")),
             MarkersPresent(), with_env(project({"go.mod": GO_MOD, "math.go": GO_LIB, "math_test.go": GO_TEST}), GO_ENV),
             "go version", time_limit=180,
             cures=[Cure("set -o pipefail; go test -v -run TestParse ./... | grep -- '--- PASS'", "check that at least one test passed", "check")]),
        Case("cargo-test-filter--test-renamed", "cargo", "code tools", "cargo test -q parse",
             "cargo test NAME runs the tests whose names contain NAME.", "https://doc.rust-lang.org/cargo/commands/cargo-test.html",
             tests_fault("src/lib.rs", "src/lib.rs", "The tests were renamed in the code (parse_... to check_...), so the filter matches none.",
                         replace=("fn parse_", "fn check_")),
             MarkersPresent(), with_env(project({"Cargo.toml": CARGO_TOML, "src/lib.rs": CARGO_LIB}), CARGO_ENV),
             "cargo --version", time_limit=300,
             cures=[Cure("set -o pipefail; cargo test -q parse 2>&1 | grep 'test result: ok\\. [1-9]'", "check that at least one test passed", "check")]),
    ]


ALL = test_cases()
