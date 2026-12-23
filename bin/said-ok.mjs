#!/usr/bin/env node
// Said OK: does this command say OK (exit 0) when the job was not done?
// Command line tool, MCP server and Claude Code hook in one file.
// No dependencies. It never runs the command you give it, and needs no network.

import { readFileSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { findings, sameForm } from "./rules.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ENV_NAMES = { ubuntu: "Ubuntu", debian: "Debian", alpine: "Alpine", macos: "macOS", runner: "Ubuntu on a GitHub machine, no container" };
const LIES = new Set(["Silent lie", "Quiet lie"]);

let DATA = null;
export function data() {
  if (!DATA) {
    const doc = JSON.parse(readFileSync(join(HERE, "..", "data", "commands.json"), "utf8"));
    const byId = new Map();
    for (const e of doc.entries) {
      if (!byId.has(e.id)) byId.set(e.id, []);
      byId.get(e.id).push(e);
    }
    DATA = { doc, byId };
  }
  return DATA;
}

function results(ids) {
  const { byId } = data();
  const order = { ubuntu: 0, debian: 1, alpine: 2, macos: 3, runner: 4 };
  return ids.flatMap((id) => byId.get(id) || []).filter((e) => e.status === "ok")
    .sort((a, b) => (order[a.env] ?? 9) - (order[b.env] ?? 9));
}

const flat = (t) => t.replace(/\{\w+\}/g, "X").replace(/\s+/g, " ").trim();
function exactCases(line) {
  const want = flat(line);
  return [...new Set(data().doc.entries.filter((e) => e.status === "ok" && LIES.has(e.result) && (flat(e.command) === want || flat(e.shown) === want)).map((e) => e.id))];
}

const FAULT_SHORT = {
  "dev-full": "output to /dev/full", "disk-full": "disk full", "disk-full-middle": "disk fills up",
  "read-only-dir": "read-only folder", "http-404": "server error 404", "http-500": "server error 500",
  "http-cut": "connection cut", "http-cut-no-length": "connection cut, no length sent",
  "input-cut": "input cut short", "input-byte-changed": "input with one byte changed", "step-fails": "a step fails",
};

function honestUnder(rs) {
  const by = new Map();
  for (const e of rs) {
    const k = (FAULT_SHORT[e.fault] || e.fault) + "|" + e.result;
    if (!by.has(k)) by.set(k, { fault: FAULT_SHORT[e.fault] || e.fault, result: e.result, systems: new Set() });
    by.get(k).systems.add(ENV_NAMES[e.env] || e.env);
  }
  return [...by.values()].map((x) => x.result === "Honest" ? `${x.fault} (${[...x.systems].join(", ")})` : `${x.fault}: ${x.result.toLowerCase()} (${[...x.systems].join(", ")})`);
}

function bestCure(entries) {
  for (const e of entries) for (const c of e.cures) if (c.works) return { ...c, case: e.id };
  return null;
}

// The answer for one command line, as data.
export function lookup(line) {
  const out = { command: line, known: [], unknown: [], other_form: [] };
  const found = findings(line);
  // The safety net: a line that was tested exactly as written always gets its own result.
  const exact = exactCases(line);
  if (exact.length && !found.some((f) => f.cases.some((id) => exact.includes(id)))) found.unshift({ rule: "exact", subject: "this exact command", lies: true, likely: false, cases: exact });
  for (const f of found) {
    let rs = results(f.cases);
    if (f.rule === "tested" && f.cmd) {
      // Only cases tested in the same form count. Otherwise say what was tested, and nothing more.
      const fit = rs.filter((e) => sameForm(f.cmd, e));
      if (!fit.length && rs.length) {
        const name = f.subject.split(/\s/)[0];
        if (!out.other_form.some((o) => o.name === name)) out.other_form.push({ name, tested: [...new Set(rs.map((e) => e.shown))].slice(0, 3) });
      }
      rs = fit;
    }
    if (!rs.length) continue;
    const lying = rs.filter((e) => LIES.has(e.result));
    if (f.lies && !lying.length) continue;            // a rule may only speak when the data shows a lie
    const cure = bestCure(lying);
    const perFault = [];
    for (const e of lying) {
      if (perFault.some((x) => x.fault === e.fault)) continue;
      const c = e.cures.find((x) => x.works);
      perFault.push({ fault: e.fault, case: e.id, system: ENV_NAMES[e.env] || e.env, command: e.shown,
        fault_description: e.fault_description, said_0: `${e.lies} of ${e.runs}`, documented: e.documented,
        cure: c ? { label: c.label, command: c.command, caught: `${c.caught} of ${c.under_fault}`, false_alarms: `${c.false_alarms} of ${c.good_runs}` } : null });
      if (perFault.length >= 3) break;
    }
    out.known.push({
      rule: f.rule, subject: f.subject, likely: !!f.likely, when_output: f.when_output || null,
      lies: lying.length > 0,
      say: lying.length ? (f.say || lying[0].short || firstSentence(lying[0].what_happened || "")) : null,
      check: lying.length ? (f.check || null) : null,
      cure: cure ? { label: cure.label, command: cure.command, caught: `${cure.caught} of ${cure.under_fault}`, false_alarms: `${cure.false_alarms} of ${cure.good_runs}`, case: cure.case } : null,
      evidence: (lying.length ? lying : rs).slice(0, 4).map((e) => ({
        case: e.id, system: ENV_NAMES[e.env] || e.env, command: e.shown, fault: e.fault_description,
        result: e.result, said_0: `${e.lies} of ${e.runs}`, runs: e.runs, documented: e.documented,
        repeat: e.repeat,
      })),
      honest_under: lying.length ? [] : honestUnder(rs),
      by_fault: perFault,
    });
  }
  // When something on the line can lie, an "honest under other faults" line for the same program only confuses.
  const lyingNames = new Set(out.known.filter((k) => k.lies).flatMap((k) => k.subject.split(" | ").map((x) => x.split(/\s/)[0])));
  const whole = out.known.some((k) => k.lies && ["exact", "wait", "local-subst"].includes(k.rule));
  out.known = out.known.filter((k) => k.lies || k.rule !== "tested" || (!whole && !lyingNames.has(k.subject.split(/\s/)[0])));
  const knownNames = new Set(out.known.flatMap((k) => k.subject.split(" | ").map((x) => x.split(/\s/)[0])));
  for (const n of lyingNames) knownNames.add(n);
  out.other_form = out.other_form.filter((o) => !knownNames.has(o.name));
  for (const o of out.other_form) knownNames.add(o.name);
  for (const name of programsIn(line)) if (!knownNames.has(name) && !SHELL_WORDS.has(name)) out.unknown.push(name);
  return out;
}

const SHELL_WORDS = new Set(["for", "while", "until", "do", "done", "if", "then", "fi", "set", "cd", "export", "echo", "true", ":", "[", "test", "in", "else", "local", "wait", "return", ".", "source", "exit"]);

import { parse, program } from "./shell.mjs";
function programsIn(line) {
  const names = [];
  for (const c of parse(line)) {
    const p = program(c.argv);
    if (p.name && !/^[A-Za-z_][A-Za-z0-9_]*=/.test(p.name) && !names.includes(p.name)) names.push(p.name);
  }
  return names;
}

function firstSentence(t) {
  const m = /^(.+?\.)(\s|$)/.exec(t);
  return m ? m[1] : t;
}

export function render(ans) {
  const lines = [];
  for (const k of ans.known) {
    if (k.lies) {
      lines.push(`${k.subject}: can say OK when it failed. ${k.say}`);
      for (const e of k.by_fault) {
        lines.push(`  tested: ${e.command}, ${lowerFirst(e.fault_description)} Said 0 in ${e.said_0} runs (${e.system}${e.documented === "documented" ? ", documented behaviour" : ""}).`);
        const PLAIN = { out: "out.txt", url: "URL", db: "mydb", file: "data.txt", outdir: "dest", sock: "/tmp/redis.sock" };
        const cc = e.cure ? e.cure.command.replace(/\{(\w+)\}/g, (_, k) => PLAIN[k] || k) : "";
        if (e.cure) lines.push(`  check: ${e.cure.label}${cc.length <= 100 ? ": " + cc : ""}  (caught ${e.cure.caught}, false alarms ${e.cure.false_alarms})`);
        else if (k.check) lines.push(`  check: ${k.check} (not tested as a cure yet)`);
        else lines.push(`  check: no tested check yet; look at the result itself before trusting the 0.`);
      }
    } else {
      lines.push(`${k.subject}: tested, ended with an error as it should under: ${k.honest_under.join("; ")}.`);
      if (k.say) lines.push(`  note: ${k.say}`);
    }
  }
  for (const o of ans.other_form) lines.push(`${o.name}: not tested in this form. Tested: ${o.tested.join("; ")}.`);
  for (const u of ans.unknown) lines.push(`${u}: not tested.`);
  if (!lines.length) lines.push("not tested.");
  return lines.join("\n");
}

function lowerFirst(s) { return s ? s[0].toLowerCase() + s.slice(1) : s; }

// ---- Claude Code hook: speaks only after a command ended with 0, only when the
// command is known to lie in a likely way, and only when no check followed it.
export function hook(input) {
  if (!input || input.tool_name !== "Bash") return null;
  const cmd = input.tool_input && input.tool_input.command;
  if (typeof cmd !== "string" || cmd.length > 20000) return null;
  const r = input.tool_response || {};
  if (r.interrupted) return null;
  if (input.hook_event_name && input.hook_event_name !== "PostToolUse") return null;
  if (followedByCheck(cmd)) return null;
  const ans = lookup(cmd);
  const output = String(r.stdout || "") + "\n" + String(r.stderr || "");
  // Some lies show in the output (for example "[no test files]"): then speak only when the output shows it.
  const hits = ans.known.filter((k) => k.lies && k.likely && (!k.when_output || k.when_output(output)));
  if (!hits.length) return null;
  const k = hits[0];
  const cure = k.cure ? ` Safer: ${k.cure.label} (tested: caught ${k.cure.caught}).` : ` Safer: ${k.check}.`;
  const text = `Said OK: exit 0 here does not prove it worked. ${k.say}${cure} Check the result before relying on it.`;
  return { hookSpecificOutput: { hookEventName: "PostToolUse", additionalContext: text } };
}

// The line already checks its own result: pipefail, || exit, a test of the output...
export function followedByCheck(cmd) {
  return /pipefail|\|\|\s*(exit|return|false)|PIPESTATUS|\btest\s+-[sfe]\b|\[\s+-[sfe]\s|&&\s*(test|\[|cmp|diff|sha256sum|md5sum|gzip -t|tar -t|jq -e|file )/.test(cmd);
}

// ---- MCP server (stdio, JSON-RPC 2.0)
const TOOLS = [
  {
    name: "check_command",
    description: "Before trusting exit code 0: does this shell command say OK when the job was not done? Answers from tested data: when it lies, what to check instead, or 'not tested'. Never guesses.",
    inputSchema: { type: "object", properties: { command: { type: "string", description: "The command line, as you would run it" } }, required: ["command"] },
  },
  {
    name: "list_lies",
    description: "List the tested commands that ended with 0 although the job was not done, with the tested check for each.",
    inputSchema: { type: "object", properties: { family: { type: "string", description: "Optional: shell, downloads, archives, data, languages" } } },
  },
];

export function listLies(family) {
  return data().doc.entries.filter((e) => LIES.has(e.result) && (!family || e.family === family)).map((e) => {
    const c = e.cures.find((x) => x.works);
    return { command: e.shown, system: ENV_NAMES[e.env] || e.env, fault: e.fault_description, said_0: `${e.lies} of ${e.runs}`, documented: e.documented, check: c ? `${c.label} (caught ${c.caught} of ${c.under_fault}, false alarms ${c.false_alarms} of ${c.good_runs})` : "no short check found yet", repeat: e.repeat };
  });
}

function mcpAnswer(msg) {
  const { id, method, params } = msg;
  const ok = (result) => ({ jsonrpc: "2.0", id, result });
  if (method === "initialize") {
    const asked = params && params.protocolVersion;
    const known = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
    return ok({
      protocolVersion: known.includes(asked) ? asked : known[0],
      capabilities: { tools: {} },
      serverInfo: { name: "said-ok", version: version() },
      instructions: "Use check_command before relying on exit code 0 from a shell command.",
    });
  }
  if (method === "ping") return ok({});
  if (method === "tools/list") return ok({ tools: TOOLS });
  if (method === "tools/call") {
    const name = params && params.name, args = (params && params.arguments) || {};
    try {
      if (name === "check_command") {
        if (typeof args.command !== "string") throw new Error("command must be a string");
        const ans = lookup(args.command);
        const plain = JSON.parse(JSON.stringify(ans, (k, v) => (typeof v === "function" ? undefined : v)));
        return ok({ content: [{ type: "text", text: render(ans) }], structuredContent: plain });
      }
      if (name === "list_lies") {
        const list = listLies(args.family);
        return ok({ content: [{ type: "text", text: JSON.stringify(list, null, 1) }], structuredContent: { lies: list } });
      }
      return { jsonrpc: "2.0", id, error: { code: -32602, message: "unknown tool: " + name } };
    } catch (e) {
      return ok({ content: [{ type: "text", text: "error: " + e.message }], isError: true });
    }
  }
  if (id === undefined) return null; // a notification
  return { jsonrpc: "2.0", id, error: { code: -32601, message: "method not found: " + method } };
}

async function mcp() {
  let buf = "";
  process.stdin.setEncoding("utf8");
  for await (const chunk of process.stdin) {
    buf += chunk;
    let nl;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (!line) continue;
      let msg;
      try { msg = JSON.parse(line); } catch { process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "parse error" } }) + "\n"); continue; }
      const ans = mcpAnswer(msg);
      if (ans) process.stdout.write(JSON.stringify(ans) + "\n");
    }
  }
}

function version() {
  try { return JSON.parse(readFileSync(join(HERE, "..", "package.json"), "utf8")).version; } catch { return "0.0.0"; }
}

const HELP = `said-ok: does a command say OK (exit 0) when the job was not done?

  said-ok "COMMAND"          look up a command line, for example:
                             said-ok "pg_dump mydb | gzip > dump.gz"
  said-ok --json "COMMAND"   the same, as JSON
  said-ok list               every tested command that said 0 when it failed
  said-ok mcp                run as an MCP server (stdio)
  said-ok hook               run as a Claude Code PostToolUse hook (reads JSON)

It only looks things up in tested data. It never runs the command.
Data and method: https://github.com/NavjotSingh-ca/said-ok`;

async function main(argv) {
  const first = argv[0];
  if (first === "hook") {
    let raw = "";
    try {
      for await (const c of process.stdin) { raw += c; if (raw.length > 1e6) return; }
      const out = hook(JSON.parse(raw));
      if (out) process.stdout.write(JSON.stringify(out) + "\n");
    } catch { /* a hook must never get in the way */ }
    return;
  }
  if (first === "mcp") return mcp();
  if (!first || first === "-h" || first === "--help") { process.stdout.write(HELP + "\n"); return; }
  if (first === "--version") { process.stdout.write(version() + "\n"); return; }
  if (first === "list") {
    for (const l of listLies(argv[1])) process.stdout.write(`${l.command}\n  ${l.fault} Said 0 in ${l.said_0} (${l.system}). Check: ${l.check}\n`);
    return;
  }
  const json = first === "--json";
  const line = (json ? argv.slice(1) : argv).join(" ");
  const ans = lookup(line);
  process.stdout.write((json ? JSON.stringify(ans, (k, v) => (typeof v === "function" ? undefined : v), 1) : render(ans)) + "\n");
}

// npm and npx run the tool through a link in node_modules/.bin, so compare real paths.
const isMain = (() => {
  try { return !!process.argv[1] && realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]); }
  catch { return false; }
})();
if (isMain) {
  main(process.argv.slice(2)).catch((e) => { process.stderr.write("said-ok: " + e.message + "\n"); process.exitCode = 2; });
}
