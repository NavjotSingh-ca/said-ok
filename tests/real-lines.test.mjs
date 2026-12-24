// Command lines as people write them, with the answer we checked by hand for each: which rules say
// "can say OK when it failed", what is called honest, and whether the hook speaks.
// After a wanted change: UPDATE=1 node --test tests/real-lines.test.mjs, then read the difference in git.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { spawnSync } from "node:child_process";
import { lookup, render, hook, data } from "../bin/said-ok.mjs";
import { tree, parse } from "../bin/shell.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const FILE = join(HERE, "real-lines.json");
const BIN = join(HERE, "..", "bin", "said-ok.mjs");
const run = (command) => hook({ hook_event_name: "PostToolUse", tool_name: "Bash", tool_input: { command }, tool_response: {} });

const answer = (line) => {
  const a = lookup(line);
  return { line, lies: a.known.filter((k) => k.lies).map((k) => `${k.rule}: ${k.subject}`), honest: a.known.filter((k) => !k.lies).map((k) => k.subject),
    other_form: a.other_form.map((o) => o.name), unknown: a.unknown, hook: !!run(line) };
};

test("real command lines get the answer that was checked by hand", () => {
  const want = JSON.parse(readFileSync(FILE, "utf8"));
  assert.ok(want.length >= 300);
  const got = want.map((w) => answer(w.line));
  if (process.env.UPDATE) writeFileSync(FILE, "[\n" + got.map((g) => JSON.stringify(g)).join(",\n") + "\n]\n");
  else got.forEach((g, i) => assert.deepEqual(g, want[i]));
});

test("a command that was honest in every test is never said to lie", () => {
  const by = new Map();
  for (const e of data().doc.entries) if (e.status === "ok") { if (!by.has(e.command)) by.set(e.command, []); by.get(e.command).push(e); }
  for (const [command, es] of by) {
    if (es.some((e) => /lie/.test(e.result))) continue;
    for (const line of [command, es[0].shown]) assert.deepEqual(lookup(line).known.filter((k) => k.lies).map((k) => k.subject), [], line);
  }
});

test("the shell checks we publish are not said to lie themselves", () => {
  for (const e of data().doc.entries) for (const c of e.cures) {
    if (!c.works || !/^(set -|setopt)|&& after|-exec|wait \$!/.test(c.command) || e.family !== "shell") continue;
    const again = lookup(c.command).known.filter((k) => k.lies && k.by_fault.some((f) => f.fault === e.fault));
    assert.deepEqual(again.map((k) => k.subject), [], c.command);
  }
});

test("here-documents, comments and strings are not read as commands", () => {
  assert.deepEqual(parse("cat <<'EOF' > f\ncurl -o x y | gzip\nEOF\necho ok").map((c) => c.argv[0]), ["cat", "echo"]);
  assert.deepEqual(parse("git commit -m \"$(cat <<'EOF'\nDon't stop; a | b\nEOF\n)\" && git push").map((c) => c.argv[0]), ["git", "git"]);
  assert.deepEqual(parse("ls # a | b; c\npwd").map((c) => c.argv[0]), ["ls", "pwd"]);
  assert.deepEqual(parse("case $1 in a|b) ls;; *) pwd;; esac").map((c) => c.argv[0]), ["ls", "pwd"]);
  assert.equal(tree("f() { ls; }; f")[0].cmds[0].type, "function");
});

test("options of bash -c count, and set -e and set +o pipefail are followed", () => {
  const lies = (l) => lookup(l).known.filter((k) => k.lies).map((k) => k.rule);
  assert.deepEqual(lies("bash -o pipefail -c 'cat a | sort > b'"), []);
  assert.deepEqual(lies("bash -c 'cat a | sort > b'"), ["pipe"]);
  assert.deepEqual(lies("set -o pipefail; set +o pipefail; cat a | sort > b"), ["pipe"]);
  assert.deepEqual(lies("set -e; cp a b; echo done"), []);
  assert.deepEqual(lies("set -e; x=$(cat f); echo $x"), []);
});

test("curl: -f, -of, --fail-early, -o - and a pipe into a shell", () => {
  const rules = (l) => lookup(l).known.filter((k) => k.lies).map((k) => k.rule);
  assert.ok(rules("curl -of URL").includes("curl-no-fail"));
  assert.ok(rules("curl --fail-early -o f URL").includes("curl-no-fail"));
  assert.ok(!rules("curl -fo f URL").includes("curl-no-fail"));
  assert.deepEqual(rules("curl -o- URL | bash"), []);
  assert.deepEqual(rules("curl -sSL https://example.com/i.sh | sh"), []);
  assert.deepEqual(rules("curl -fsSL https://example.com/i.sh | sh"), ["pipe"]);
  assert.equal(run("curl -s -o f -w '%{http_code}' URL"), null);
});

test("a check that does not fit the line is not offered", () => {
  assert.match(render(lookup("find . -exec mv {} {}.old \\;")), /works only when \{\} is the last word/);
  assert.match(render(lookup("sh -c 'pg_restore -l d | sort > l'")), /run it with bash/);
  assert.match(render(lookup("grep fox data.txt > out.txt")), /Put set -o pipefail in front/);
});

test("Windows input gets a plain answer", () => {
  assert.match(render(lookup("Invoke-WebRequest -Uri https://x -OutFile f.zip")), /Windows is not tested/);
  assert.match(render(lookup("curl.exe -o f.zip https://x")), /Windows is not tested/);
  assert.equal(lookup("cp a b\r\ncp c d\r\n").unknown.length, 0);
});

test("odd and very long input ends soon and never throws", () => {
  const odd = ["", " ", "\n", "|", "&&", ")", "$(", "((", "[[", "<<", "'", "\"$(\"", "for", "if", "case x in", "done", "\0", "`", "\\", "constructor", "__proto__ x", "$'"];
  const long = ["(".repeat(90000), "'\"".repeat(40000), "x=$(".repeat(15000), "1".repeat(90000), "cat <<E\n".repeat(9000), "a | ".repeat(20000), "z".repeat(2000000)];
  for (const s of [...odd, ...long]) {
    const t = Date.now();
    assert.ok(render(lookup(s)).length > 0);
    assert.ok(Date.now() - t < 5000, s.slice(0, 20));
  }
});

test("the command line: standard input, separate words, unknown options", () => {
  const cli = (args, input) => spawnSync("node", [BIN, ...args], { input, encoding: "utf8" });
  assert.match(cli(["-"], "curl -s -o f URL\n").stdout, /can say OK/);
  assert.match(cli(["find", ".", "-name", "*.log", "-exec", "gzip", "{}", ";"]).stdout, /find -exec/);
  assert.equal(cli(["--nope"]).status, 2);
  assert.equal(cli(["list", "nope"]).status, 2);
});

test("the MCP server survives bad messages", () => {
  const r = spawnSync("node", [BIN, "mcp"], { input: 'null\n[]\n{bad\n{"jsonrpc":"2.0","id":9,"method":"ping"}\n', encoding: "utf8" });
  const got = r.stdout.trim().split("\n").map((l) => JSON.parse(l));
  assert.equal(r.status, 0);
  assert.deepEqual(got[3], { jsonrpc: "2.0", id: 9, result: {} });
});
