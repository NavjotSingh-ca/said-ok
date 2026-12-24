#!/usr/bin/env node
// Said OK: does this command say OK (exit 0) when the job was not done?
// Command line tool, MCP server and Claude Code hook. The lookup itself is in answer.mjs.
// No dependencies. It never runs the command you give it, and needs no network.

import { readFileSync, realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { lookup, render, data, useSource, bestCure, systemName, LIES } from "./answer.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
useSource(() => JSON.parse(readFileSync(join(HERE, "..", "data", "commands.json"), "utf8")));
export { lookup, render, data };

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
