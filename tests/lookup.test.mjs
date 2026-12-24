// Tests for the lookup tool, the hook and the MCP server. Run: node --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, mkdtempSync, symlinkSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { lookup, render, hook, followedByCheck, data } from "../bin/said-ok.mjs";
import { parse, program, hasFlag } from "../bin/shell.mjs";
import { ALL_CASE_IDS } from "../bin/rules.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const BIN = join(ROOT, "bin", "said-ok.mjs");

test("the shell reader splits pipes, lists and loops", () => {
  const c = parse("cat a | gzip > b.gz && for f in *.log; do gzip \"$f\"; done; echo done");
  assert.deepEqual(c.map((x) => x.argv[0]), ["cat", "gzip", "for", "gzip", "done", "echo"]);
  assert.equal(c[0].pipeSize, 2);
  assert.equal(c[1].redirects[0].target, "b.gz");
  assert.equal(c[3].loop, "for");
});

test("quotes keep operators inside words", () => {
  const c = parse("echo 'a | b; c' && grep \"x && y\" f");
  assert.equal(c.length, 2);
  assert.equal(c[0].argv[1], "a | b; c");
});

test("wrappers are skipped to find the program", () => {
  assert.equal(program(["sudo", "-E", "env", "A=1", "timeout", "30", "curl", "-o", "x"]).name, "curl");
  assert.equal(program(["/usr/bin/curl"]).name, "curl");
});

test("short option clusters are read", () => {
  assert.ok(hasFlag(["-sSfL"], ["f"], ["--fail"]));
  assert.ok(!hasFlag(["-sSL"], ["f"], ["--fail"]));
  assert.ok(hasFlag(["--fail-with-body"], ["f"], ["--fail-with-body"]));
});

test("curl without --fail is reported, with the tested check", () => {
  const a = lookup("curl -s -o page.html https://example.com/x");
  const k = a.known.find((x) => x.rule === "curl-no-fail");
  assert.ok(k && k.lies);
  assert.ok(k.cure && /fail/.test(k.cure.label));
  assert.match(render(a), /can say OK when it failed/);
});

test("curl with --fail is not reported as lying about 404", () => {
  const a = lookup("curl -fsS -o page.html https://example.com/x");
  assert.ok(!a.known.some((x) => x.rule === "curl-no-fail"));
});

test("a pipe is reported, and pipefail silences it", () => {
  assert.ok(lookup("pg_dump db | gzip > db.gz").known.some((k) => k.rule === "pipe" && k.lies));
  assert.ok(!lookup("set -o pipefail; pg_dump db | gzip > db.gz").known.some((k) => k.rule === "pipe"));
  assert.ok(!lookup("set -euo pipefail\npg_dump db | gzip > db.gz").known.some((k) => k.rule === "pipe"));
});

test("unknown programs say not tested, never a guess", () => {
  const a = lookup("frobnicate --all");
  assert.deepEqual(a.known, []);
  assert.deepEqual(a.unknown, ["frobnicate"]);
  assert.match(render(a), /frobnicate: not tested/);
});

test("honest programs say so", () => {
  const a = lookup("cp a b");
  assert.ok(a.known.length && a.known.every((k) => !k.lies));
});

test("every case id named by the rules exists in the data", () => {
  const { byId } = data();
  const missing = ALL_CASE_IDS(readFileSync(join(ROOT, "bin", "rules.mjs"), "utf8")).filter((id) => !byId.has(id));
  assert.deepEqual(missing, []);
});

test("every number the lookup prints comes from the data", () => {
  const { byId } = data();
  const a = lookup("cat data.txt | gzip > data.txt.gz");
  for (const k of a.known) for (const e of k.evidence) {
    const rows = byId.get(e.case);
    assert.ok(rows.some((r) => `${r.lies} of ${r.runs}` === e.said_0));
  }
});

// ---- the hook

const ev = (command, extra = {}) => ({ hook_event_name: "PostToolUse", tool_name: "Bash", tool_input: { command }, tool_response: { stdout: "", stderr: "" }, ...extra });

test("the hook speaks after a likely lie", () => {
  const out = hook(ev("curl -s -o release.tar.gz https://example.com/r.tgz"));
  assert.ok(out && out.hookSpecificOutput.additionalContext.includes("--fail"));
  assert.ok(out.hookSpecificOutput.additionalContext.length < 400);
});

test("the hook is silent for honest and unknown commands", () => {
  for (const c of ["ls -la", "git status", "npm test", "cp a b", "python3 app.py", "make", "frobnicate"]) assert.equal(hook(ev(c)), null, c);
});

test("the hook is silent when the line already checks itself", () => {
  assert.equal(hook(ev("set -o pipefail; cat a | gzip > a.gz")), null);
  assert.equal(hook(ev("curl -s -o f URL || exit 1")), null);
  assert.ok(followedByCheck("curl -s -o f u && test -s f"));
});

test("the hook is silent for unlikely faults (a full disk)", () => {
  assert.equal(hook(ev("node build.js > out.txt")), null);
});

test("the hook ignores other tools and failed runs", () => {
  assert.equal(hook({ hook_event_name: "PostToolUse", tool_name: "Write", tool_input: {} }), null);
  assert.equal(hook({ ...ev("curl -o f u"), hook_event_name: "PostToolUseFailure" }), null);
  assert.equal(hook({ ...ev("curl -o f u"), tool_response: { interrupted: true } }), null);
});

test("the hook process stays silent on bad input and never fails", () => {
  for (const input of ["", "not json", "{}", JSON.stringify({ tool_name: "Bash", tool_input: { command: 5 } })]) {
    const r = spawnSync("node", [BIN, "hook"], { input, encoding: "utf8" });
    assert.equal(r.status, 0);
    assert.equal(r.stdout, "");
  }
});

test("the hook is fast", () => {
  const t = Date.now();
  const r = spawnSync("node", [BIN, "hook"], { input: JSON.stringify(ev("cat a | gzip > b.gz")), encoding: "utf8" });
  assert.equal(r.status, 0);
  assert.ok(Date.now() - t < 2000, "took " + (Date.now() - t) + " ms");
});

// ---- the MCP server

test("the MCP server answers initialize, tools/list and tools/call", () => {
  const msgs = [
    { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "t", version: "1" } } },
    { jsonrpc: "2.0", method: "notifications/initialized" },
    { jsonrpc: "2.0", id: 2, method: "tools/list" },
    { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "check_command", arguments: { command: "find . -name '*.log' -exec gzip {} \\;" } } },
    { jsonrpc: "2.0", id: 4, method: "nope" },
  ];
  const r = spawnSync("node", [BIN, "mcp"], { input: msgs.map((m) => JSON.stringify(m)).join("\n") + "\n", encoding: "utf8" });
  const answers = r.stdout.trim().split("\n").map((l) => JSON.parse(l));
  assert.equal(answers.length, 4);
  assert.equal(answers[0].result.protocolVersion, "2025-06-18");
  assert.deepEqual(answers[1].result.tools.map((t) => t.name), ["check_command", "list_lies"]);
  assert.match(answers[2].result.content[0].text, /find -exec/);
  assert.equal(answers[3].error.code, -32601);
});

test("package.json points to the right files", () => {
  const p = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));
  assert.equal(p.bin["said-ok"], "bin/said-ok.mjs");
});

test("the hook reads the output for test runners and apt-get", () => {
  const withOut = (command, stdout, stderr = "") => hook({ hook_event_name: "PostToolUse", tool_name: "Bash", tool_input: { command }, tool_response: { stdout, stderr } });
  assert.equal(withOut("go test ./...", "ok  \texample.com/m\t0.01s\n"), null);
  assert.ok(withOut("go test ./...", "?   \texample.com/m\t[no test files]\n"));
  assert.equal(withOut("cargo test parse", "running 3 tests\ntest result: ok. 3 passed"), null);
  assert.ok(withOut("cargo test parse", "running 0 tests\ntest result: ok. 0 passed; 0 failed; 3 filtered out"));
  assert.equal(withOut("node --test", "# tests 3\n# pass 3\n"), null);
  assert.ok(withOut("node --test", "# tests 0\n# pass 0\n"));
  assert.equal(withOut("sudo apt-get update", "Hit:1 http://archive.ubuntu.com noble InRelease\n"), null);
  assert.ok(withOut("sudo apt-get update", "", "W: Failed to fetch http://x/Packages  500\n"));
  assert.equal(withOut("psql -f schema.sql", ""), null);
  assert.ok(withOut("psql -f schema.sql", "", "psql:schema.sql:3: ERROR:  duplicate key\n"));
  assert.equal(withOut("psql -v ON_ERROR_STOP=1 -f schema.sql", "", "psql:schema.sql:3: ERROR:  duplicate key\n"), null);
});

test("no program has two case labels in the rules (the second would never run)", () => {
  const src = readFileSync(join(ROOT, "bin", "rules.mjs"), "utf8");
  const labels = [...src.matchAll(/^\s*case "([^"]+)":/gm)].map((m) => m[1]);
  const twice = labels.filter((l, i) => labels.indexOf(l) !== i);
  assert.deepEqual(twice, []);
});

test("go test with no test files is caught", () => {
  const ans = lookup("go test ./...");
  assert.ok(ans.known.some((k) => k.rule === "go-test" && k.lies));
});

test("the tool works when run through a link, as npm and npx run it", () => {
  const dir = mkdtempSync(join(tmpdir(), "said-ok-link-"));
  try {
    const link = join(dir, "said-ok");
    symlinkSync(BIN, link);
    const r = spawnSync("node", [link, "--version"], { encoding: "utf8" });
    assert.match(r.stdout, /^\d+\.\d+\.\d+/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("a result counts only for the same form of a command", () => {
  const lies = (c) => lookup(c).known.filter((k) => k.lies).map((k) => k.rule);
  assert.deepEqual(lies("unzip a.zip"), []);
  assert.deepEqual(lies("unzip -p a.zip > x"), ["tested"]);
  assert.deepEqual(lies("openssl version"), []);
  assert.deepEqual(lies("openssl dgst -sha256 f > s"), ["tested"]);
  assert.deepEqual(lies("sqlite3 a.db 'select 1'"), []);
  assert.match(render(lookup("openssl version")), /openssl version: not tested/);
  assert.match(render(lookup("gzip data.txt")), /gzip: not tested in this form/);
  assert.ok(!/tar/.test(render(lookup("wget -q https://example.com/a"))));
  assert.ok(!lies("strings a | grep x").includes("tested"));
});

test("a job in the background followed by wait is not called honest", () => {
  const out = render(lookup("gzip -c data.txt > data.txt.gz & wait"));
  assert.match(out, /can say OK when it failed/);
  assert.ok(!/as it should/.test(out));
  assert.ok(!lookup("gzip -c a > b & wait $!").known.some((k) => k.rule === "wait"));
});

test("every published lie is found when its own command is looked up", () => {
  const missed = new Set();
  for (const e of data().doc.entries) {
    if (e.status !== "ok" || !/lie/.test(e.result)) continue;
    if (!lookup(e.command).known.some((k) => k.lies)) missed.add(e.command);
  }
  assert.deepEqual([...missed], []);
});

test("docker run -d, docker run and docker compose up are different forms", () => {
  const known = (c) => lookup(c).known.filter((k) => k.lies).flatMap((k) => k.evidence.map((e) => e.command));
  assert.ok(known("docker run -d --name web nginx").length && known("docker run -d --name web nginx").every((c) => /docker run -d/.test(c)));
  assert.deepEqual(known("docker run --rm alpine echo hi"), []);
  assert.deepEqual(known("docker compose up"), []);
  assert.ok(known("docker compose up -d").length && known("docker compose up -d").every((c) => /compose up -d/.test(c)));
});
