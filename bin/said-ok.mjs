#!/usr/bin/env node
// Said OK: does this command say OK (exit 0) when the job was not done?
// Command line tool, MCP server and Claude Code hook in one file.
// No dependencies. It never runs the command you give it, and needs no network.

import { readFileSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { analyze } from "./rules.mjs";
import { canonical } from "./shell.mjs";
import { sameForm, distance, subcommand } from "./forms.mjs";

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
let EXACT = null;
/** The cases tested exactly as this line is written, word for word. */
function exactCases(line) {
  if (!EXACT) {
    EXACT = new Map();
    for (const e of data().doc.entries) if (e.status === "ok") for (const t of new Set([flat(e.command), flat(e.shown)])) {
      if (!EXACT.has(t)) EXACT.set(t, new Set());
      EXACT.get(t).add(e.id);
    }
  }
  return [...(EXACT.get(flat(line)) || [])];
}

const FAULT_SHORT = {
  "dev-full": "output to /dev/full", "disk-full": "disk full", "disk-full-middle": "disk fills up",
  "read-only-dir": "read-only folder", "http-404": "server error 404", "http-403": "server error 403", "http-429": "server error 429",
  "http-500": "server error 500", "http-login-page": "a sign-in page sent with 200",
  "http-cut": "connection cut", "http-cut-no-length": "connection cut, no length sent",
  "input-cut": "input cut short", "input-byte-changed": "input with one byte changed", "step-fails": "a step fails",
  "file-size-limit": "file size limit", "open-files-limit": "too few open files allowed", "mirror-down": "package mirror down",
  "bad-statement": "a bad SQL statement", "bad-command": "a bad command", "db-missing": "database file missing",
  "tests-not-found": "no tests found", "test-renamed": "the test has another name", "program-dies": "the program dies at once", "port-taken": "port taken",
};
const faultName = (id) => FAULT_SHORT[id] || id;
const systemName = (env) => ENV_NAMES[env] || env;

/** "connection cut (Ubuntu, Debian); disk full (Ubuntu)" */
function perFaultText(rs) {
  const by = new Map();
  for (const e of rs) {
    if (!by.has(e.fault)) by.set(e.fault, new Set());
    by.get(e.fault).add(systemName(e.env));
  }
  return [...by].map(([f, sys]) => `${faultName(f)} (${[...sys].join(", ")})`);
}

/** The tested check to show: one that worked on every system where it was tried, if there is one. */
function bestCure(entries) {
  const score = new Map();
  for (const e of entries) for (const c of e.cures) {
    const s = score.get(c.label) || { cure: c, e, works: 0, fails: 0 };
    if (c.works) { if (!s.works) { s.cure = c; s.e = e; } s.works++; } else s.fails++;
    score.set(c.label, s);
  }
  const best = [...score.values()].filter((s) => s.works).sort((a, b) => a.fails - b.fails || (a.fails + b.fails ? b.works - a.works : 0))[0];
  return best ? { ...best.cure, case: best.e.id } : null;
}
const cureData = (c) => ({ label: c.label, command: c.command, caught: `${c.caught} of ${c.under_fault}`, false_alarms: `${c.false_alarms} of ${c.good_runs}`, case: c.case });

/** What a tested form did, in a few words: "said 0: disk full (Alpine)" or "ended with an error". */
function outcome(rs) {
  const lying = rs.filter((e) => LIES.has(e.result));
  if (lying.length) return `said 0: ${perFaultText(lying).slice(0, 2).join("; ")}`;
  const odd = rs.filter((e) => e.result !== "Honest");
  if (odd.length === rs.length) return `${odd[0].result.toLowerCase()}: ${faultName(odd[0].fault)}`;
  return "ended with an error, as it should";
}
function otherForm(name, cmd, rs) {
  const forms = new Map();
  for (const e of rs) { if (!forms.has(e.shown)) forms.set(e.shown, []); forms.get(e.shown).push(e); }
  const near = [...forms].map(([shown, es]) => ({ shown, es, d: cmd ? distance(cmd, es[0]) : 0 })).sort((a, b) => a.d - b.d).slice(0, 3);
  return { name, tested: near.map((x) => x.shown), results: near.map((x) => ({ command: x.shown, outcome: outcome(x.es) })) };
}

// Built into the shell, or too small to matter: never listed as "not tested".
const SHELL_WORDS = new Set(["set", "setopt", "shopt", "cd", "pushd", "popd", "export", "echo", "printf", "true", "false", ":", "[", "[[", "((", "test", "local", "wait", "return",
  ".", "source", "exit", "exec", "eval", "read", "shift", "trap", "unset", "readonly", "declare", "typeset", "alias", "unalias", "umask", "ulimit", "break", "continue", "command", "builtin",
  "type", "hash", "which", "let", "getopts", "jobs", "kill", "disown", "pwd", "sleep", "seq", "yes", "autoload", "compdef", "unsetopt", "sudo", "env", "time"]);

const POWERSHELL = /^\s*(PS [A-Z]:|@echo off|REM )|\b(Invoke|Set|Get|New|Write|Remove|Start|Stop|Out|Expand|Import|Where|ForEach|Test|Add|Copy|Join|Select|ConvertTo|ConvertFrom)-[A-Z][A-Za-z]+\b|\$env:\w|(^|\s|=|")%[A-Za-z_]+%/m;
const WINDOWS = /^\s*([A-Z]:\\|\.\\\w)|(^|[\s\\/])\w+\.(exe|bat|cmd|ps1)\b/m;

/** Text copied from a page: Windows line ends, "$ " in front of each command, no-break spaces. */
function clean(text) {
  let t = String(text).replace(/\r\n?/g, "\n").replace(/[\u00a0\u2007\u202f]/g, " ").replace(/[\u200b\ufeff\0]/g, "");
  const lines = t.split("\n");
  if (/^\s*\$\s+\S/.test(lines.find((l) => l.trim() && !/^\s*#/.test(l)) || "")) {
    // a terminal copied with its prompts: keep the commands, drop what they printed
    const kept = [];
    let more = false;
    for (const l of lines) {
      const m = /^\s*\$\s+(.*)$/.exec(l);
      if (m) kept.push(m[1]); else if (more) kept.push(l.replace(/^\s*>\s?/, "")); else continue;
      more = /\\$/.test(kept[kept.length - 1]);
    }
    t = kept.join("\n");
  }
  return t.trim();
}

// The answer for one command line, as data.
export function lookup(text) {
  const line = clean(text);
  const out = { command: String(text), known: [], unknown: [], other_form: [], notes: [] };
  if (!line) { out.notes.push("Nothing to look up: give a command line."); return out; }
  if (line.length > 100000) { out.notes.push("Too long to read (over 100,000 characters). Look up the commands one by one."); return out; }
  if (POWERSHELL.test(line)) {
    out.notes.push("This looks like Windows PowerShell or cmd. Windows is not tested, so there is nothing to say about it.");
    return out;
  }
  const { findings: found, notes, programs, defined } = analyze(line);
  // A line that was tested exactly as written always gets its own result.
  const exact = exactCases(line);
  const exactLies = exact.length > 0 && results(exact).some((e) => LIES.has(e.result));
  if (exact.length && (exactLies ? !found.some((f) => f.cases.some((id) => exact.includes(id)) && (f.rule !== "tested" || results(exact).some((e) => sameForm(f.cmd, e)))) : true)) {
    if (!exactLies) for (let i = found.length - 1; i >= 0; i--) if (found[i].rule !== "make") found.splice(i, 1);
    found.unshift({ rule: "exact", subject: line.length > 60 ? "this exact command" : line, names: programs, lies: exactLies, likely: false, whole: true, cases: exact });
  }
  const others = new Set();
  for (const f of found) {
    let rs = results(f.cases);
    if (f.rule === "tested" && f.cmd) {
      // Only cases tested in the same form count. Otherwise say what was tested, and nothing more.
      const fit = rs.filter((e) => sameForm(f.cmd, e));
      const sub = !fit.length && rs.length ? subcommand(f.cmd) : "";
      if (sub && rs.every((e) => distance(f.cmd, e) >= 5)) others.add(`${f.names[0]} ${sub}`);        // another job of the same program
      else if (!fit.length && rs.length && !out.other_form.some((o) => o.name === f.subject)) out.other_form.push(otherForm(f.subject, f.cmd, rs));
      rs = fit;
      const job = rs.length ? subcommand(f.cmd) : "";
      if (job && job !== "program" && !f.subject.includes(" ")) f.subject += " " + job;
    }
    if (!rs.length) continue;
    if (f.by_cure) {
      // The safer form itself: it was run under the same faults, as the check for the plain form.
      const ran = rs.filter((e) => e.cures.some((c) => c.works && c.label.startsWith(f.by_cure)));
      if (!ran.length) continue;
      out.known.push({ rule: f.rule, subject: f.subject, names: f.names, likely: false, lies: false, say: null, check: null, cure: null, by_fault: [],
        evidence: ran.slice(0, 4).map((e) => evidence(e)), honest_under: perFaultText(ran), other_results: [], when_output: null });
      continue;
    }
    const lying = rs.filter((e) => LIES.has(e.result));
    if (f.lies && !lying.length) continue;            // a rule may only speak when the data shows a lie
    const cure = f.no_cure ? null : bestCure(lying);
    const perFault = [];
    for (const e of lying) {
      if (perFault.some((x) => x.fault === e.fault)) continue;
      const same = lying.filter((x) => x.fault === e.fault);
      const c = f.no_cure ? null : bestCure(same);
      perFault.push({ fault: e.fault, case: e.id, system: [...new Set(same.map((x) => systemName(x.env)))].join(", "), command: e.shown,
        fault_description: e.fault_description, said_0: `${e.lies} of ${e.runs}`, documented: e.documented, cure: c ? cureData(c) : null });
      if (perFault.length >= 3) break;
    }
    const honest = rs.filter((e) => e.result === "Honest");
    const odd = rs.filter((e) => !LIES.has(e.result) && e.result !== "Honest" && e.result !== "Not a test");
    if (!lying.length && !honest.length && !odd.length) continue;
    if (!lying.length && out.known.some((k) => k.subject === f.subject && k.evidence[0].case === rs[0].id)) continue;    // mkdir a; mkdir b
    out.known.push({
      rule: f.rule, subject: f.subject, names: f.names || [], likely: !!f.likely, when_output: f.when_output || null, whole: !!f.whole,
      lies: lying.length > 0,
      say: lying.length ? (f.say || lying[0].short || firstSentence(lying[0].what_happened || "")) : null,
      check: lying.length ? (f.check || null) : null,
      cure: cure ? cureData(cure) : null,
      evidence: (lying.length ? lying : rs).slice(0, 4).map((e) => evidence(e)),
      honest_under: lying.length ? [] : perFaultText(honest),
      other_results: lying.length ? [] : odd.map((e) => `${faultName(e.fault)} (${systemName(e.env)}): ${e.result.toLowerCase()}`),
      by_fault: perFault,
      honest_on: lying.length ? [...new Set(honest.filter((e) => lying.some((x) => x.id === e.id)).map((e) => systemName(e.env)))] : [],
    });
  }
  // When something on the line can lie, an "honest under other faults" line for the same program only confuses.
  const lyingNames = new Set(out.known.filter((k) => k.lies).flatMap((k) => k.names));
  const whole = out.known.some((k) => k.lies && k.whole);
  out.known = out.known.filter((k) => k.lies || k.rule !== "tested" || (!whole && !k.names.some((n) => lyingNames.has(n))));
  out.known.sort((a, b) => b.lies - a.lies || b.likely - a.likely);
  const knownNames = new Set(out.known.flatMap((k) => k.names));
  out.other_form = out.other_form.filter((o) => !knownNames.has(o.name.split(" ")[0]) && !SHELL_WORDS.has(o.name));
  const named = new Set([...knownNames, ...out.other_form.map((o) => o.name.split(" ")[0])]);
  for (const o of others) if (!out.other_form.some((x) => x.name === o)) named.add(o.split(" ")[0]);
  out.unknown = programs.filter((p) => !named.has(p) && !named.has(canonical(p)) && !SHELL_WORDS.has(p) && !defined.has(p) && !p.includes("$"));
  out.unknown.push(...others);
  if (programs.some((p) => p.includes("$"))) out.notes.push("A program whose name is in a variable is not looked up.");
  out.notes.push(...notes);
  if (out.known.some((k) => k.lies) && /&&\s*(!\s*)?(test|\[\[?|cmp|diff|sha256sum|md5sum|sha512sum|head|tail|grep|gzip -t|tar -t|jq -e|echo '[^']*' \| *sha256sum)(\s|$)/.test(line))
    out.notes.push("The line goes on to check something itself. What is said here is about each command before such a check.");
  if (WINDOWS.test(line)) out.notes.unshift("This looks like a Windows command. Windows is not tested; the results are for Linux and some for macOS.");
  return out;
}
const evidence = (e) => ({ case: e.id, system: systemName(e.env), command: e.shown, fault: e.fault_description,
  result: e.result, said_0: `${e.lies} of ${e.runs}`, runs: e.runs, documented: e.documented, repeat: e.repeat });

function firstSentence(t) {
  const m = /^(.+?\.)(\s|$)/.exec(t);
  return m ? m[1] : t;
}

const PLAIN = { out: "out.txt", url: "URL", db: "mydb", file: "data.txt", outdir: "dest", sock: "/tmp/redis.sock", name: "NAME", prog: "myprogram", sha256: "SHA256" };
const plain = (t) => t.replace(/(?<!\$|\{)\{(\w+)\}(?!\})/g, (m, k) => PLAIN[k] || m);

// Things a tested check does not cover, said next to it.
function caution(cure) {
  if (/\| cat > /.test(cure.command) && !/pipefail/.test(cure.command)) return "put set -o pipefail in front, or the pipe hides a failure of the command itself";
  if (/^add -v ON_ERROR|^\s*$/.test(cure.label)) return "";
  if (/look for ERR/.test(cure.label)) return "only errors that start with ERR were tested; WRONGTYPE, NOAUTH and others have another first word";
  if (/^\s*set -o pipefail; node --test/.test(cure.command)) return "newer Node versions print other text; add --test-reporter=tap";
  return "";
}

const MANY = 8;
export function render(ans) {
  const lines = [];
  const lies = ans.known.filter((k) => k.lies);
  for (const k of lies.slice(0, MANY)) {
    lines.push(`${k.subject}: can say OK when it failed. ${k.say}`);
    const groups = [];
    for (const e of k.by_fault) {
      const g = groups.find((x) => x[0].command === e.command && x[0].said_0 === e.said_0 && x[0].system === e.system && (x[0].cure || {}).label === (e.cure || {}).label);
      if (g) g.push(e); else groups.push([e]);
    }
    for (const g of groups) {
      const e = g[0];
      lines.push(g.length === 1
        ? `  tested: ${e.command}, ${lowerFirst(e.fault_description)} Said 0 in ${e.said_0} runs (${e.system}${e.documented === "documented" ? "; documented behaviour" : ""}).`
        : `  tested: ${e.command}, with each of: ${g.map((x) => faultName(x.fault)).join(", ")}. Said 0 in ${e.said_0} runs each (${e.system}${e.documented === "documented" ? "; documented behaviour" : ""}).`);
      if (e.cure) {
        const cc = plain(e.cure.command);
        lines.push(`  check: ${e.cure.label} (tested${cc.length <= 100 ? " as: " + cc : ""}; caught ${e.cure.caught}, false alarms ${e.cure.false_alarms})`);
        const c = caution(e.cure);
        if (c) lines.push(`  note: ${c}.`);
      } else if (k.check) lines.push(`  check: ${k.check} (not tested as a check for this)`);
      else lines.push("  check: no tested check yet; look at the result itself before trusting the 0.");
    }
    if (k.honest_on.length) lines.push(`  not everywhere: ${k.honest_on.join(", ")} ended with an error as it should.`);
  }
  if (lies.length > MANY) lines.push(`... and ${lies.length - MANY} more places on these lines. Look them up one by one.`);
  const honest = ans.known.filter((k) => !k.lies);
  for (const k of honest.slice(0, MANY)) {
    if (k.honest_under.length) lines.push(`${k.subject}: tested, ended with an error as it should under: ${k.honest_under.join("; ")}.`);
    if (k.other_results.length) lines.push(`${k.subject}: tested, ${k.other_results.join("; ")}.`);
  }
  if (honest.length > MANY) lines.push(`... and ${honest.length - MANY} more tested and honest: ${[...new Set(honest.slice(MANY).map((k) => k.subject))].join(", ")}.`);
  const others = ans.other_form;
  for (const o of others.slice(0, MANY)) lines.push(`${o.name}: not tested in this form. Tested: ${o.results.map((r) => `${r.command} [${r.outcome}]`).join("; ")}.`);
  if (others.length > MANY) lines.push(`Not tested in this form either: ${others.slice(MANY).map((o) => o.name).join(", ")}.`);
  if (ans.unknown.length) lines.push(`${ans.unknown.slice(0, 15).join(", ")}${ans.unknown.length > 15 ? ` and ${ans.unknown.length - 15} more` : ""}: not tested.`);
  for (const n of ans.notes) lines.push(`note: ${n}`);
  if (!ans.known.length && !others.length && !ans.unknown.length) lines.unshift("not tested.");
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

// The line already deals with a failure: pipefail, || something, $?, a test of the output...
export function followedByCheck(cmd) {
  return /pipefail|\|\||PIPESTATUS|\$\?|\btest\s+-[sfe]\b|\[\s+-[sfe]\s|&&\s*(test|\[|cmp|diff|sha256sum|md5sum|gzip -t|tar -t|jq -e|file )/.test(cmd);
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
    description: "List the tested commands that ended with 0 although the job was not done, with the tested check for each. The whole list is long: give a family.",
    inputSchema: { type: "object", properties: { family: { type: "string", description: "Optional, one of: FAMILIES" } } },
  },
];

/** Every tested command that said 0, one entry per command and fault, with the systems side by side. */
export function listLies(family) {
  const rows = new Map();
  for (const e of data().doc.entries) {
    if (!LIES.has(e.result) || (family && e.family !== family)) continue;
    const k = e.shown + "|" + e.fault;
    if (!rows.has(k)) rows.set(k, []);
    rows.get(k).push(e);
  }
  return [...rows.values()].map((es) => {
    const e = es[0], c = bestCure(es);
    return { command: e.shown, family: e.family, fault: e.fault_description, said_0: es.map((x) => `${systemName(x.env)} ${x.lies} of ${x.runs}`).join(", "), documented: e.documented,
      check: c ? `${c.label} (caught ${c.caught} of ${c.under_fault}, false alarms ${c.false_alarms} of ${c.good_runs})` : "no short check found yet", repeat: e.repeat };
  });
}
export const families = () => [...new Set(data().doc.entries.filter((e) => LIES.has(e.result)).map((e) => e.family))].sort();

function mcpAnswer(msg) {
  if (!msg || typeof msg !== "object" || Array.isArray(msg)) return { jsonrpc: "2.0", id: null, error: { code: -32600, message: "invalid request" } };
  const { id, method, params } = msg;
  if (id === undefined) return null;                       // a notification gets no answer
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
  if (method === "tools/list") return ok({ tools: JSON.parse(JSON.stringify(TOOLS).replace("FAMILIES", families().join(", "))) });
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
        if (args.family !== undefined && !families().includes(args.family)) throw new Error(`no such family. The families are: ${families().join(", ")}`);
        const list = listLies(args.family);
        return ok({ content: [{ type: "text", text: list.map((l) => `${l.command}\n  ${l.fault} Said 0: ${l.said_0}. Check: ${l.check}`).join("\n") }] });
      }
      return { jsonrpc: "2.0", id, error: { code: -32602, message: "unknown tool: " + name } };
    } catch (e) {
      return ok({ content: [{ type: "text", text: "error: " + e.message }], isError: true });
    }
  }
  if (method === undefined) return null;                   // an answer to something we never asked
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
  said-ok -                  the same for a script on standard input: said-ok - < build.sh
  said-ok list [FAMILY]      every tested command that said 0 when it failed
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
    if (argv[1] && !families().includes(argv[1])) return stop(`no such family: ${argv[1]}. The families are: ${families().join(", ")}`);
    for (const l of listLies(argv[1])) process.stdout.write(`${l.command}\n  ${l.fault} Said 0: ${l.said_0}. Check: ${l.check}\n`);
    return;
  }
  const json = first === "--json";
  const rest = json ? argv.slice(1) : argv;
  if (!rest.length) return stop("--json needs a command line");
  let line = rest[0];
  if (rest.length === 1 && line === "-") { line = ""; process.stdin.setEncoding("utf8"); for await (const c of process.stdin) line += c; }
  else if (rest.length === 1 && /^--?[a-z-]+$/i.test(line)) return stop(`unknown option: ${line} (see said-ok --help)`);
  // Given as separate words (said-ok curl -o "my file" URL): put quotes back where they are needed.
  else if (rest.length > 1) line = rest.map((a) => (/^[\w@%+=:,./~{}^-]+$/.test(a) || a === ";" && !rest.includes("-exec") ? a : a === "|" || a === "||" || a === "&&" || a === "&" || a === ">" || a === ">>" || a === "<" ? a : "'" + a.replace(/'/g, "'\\''") + "'")).join(" ");
  const ans = lookup(line);
  process.stdout.write((json ? JSON.stringify(ans, (k, v) => (typeof v === "function" ? undefined : v), 1) : render(ans)) + "\n");
}
function stop(message) { process.stderr.write("said-ok: " + message + "\n"); process.exitCode = 2; }

// npm and npx run the tool through a link in node_modules/.bin, so compare real paths.
const isMain = (() => {
  try { return !!process.argv[1] && realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1]); }
  catch { return false; }
})();
if (isMain) {
  process.stdout.on("error", (e) => { if (e.code === "EPIPE") process.exit(0); throw e; });       // said-ok list | head
  main(process.argv.slice(2)).catch((e) => { process.stderr.write("said-ok: " + e.message + "\n"); process.exitCode = 2; });
}
