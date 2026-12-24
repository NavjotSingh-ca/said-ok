// Copy of bin/answer.mjs, made by tools/build_site.py.
// The answer for one command line: which tested results count for it, and how to say it.
// No files are read here, so the same code runs in the command line tool and on the site (docs/).
// Where the data comes from is set with useSource().

import { analyze } from "./rules.js";
import { canonical } from "./shell.js";
import { sameForm, distance, subcommand } from "./forms.js";

const ENV_NAMES = { ubuntu: "Ubuntu", debian: "Debian", alpine: "Alpine", macos: "macOS", runner: "Ubuntu on a GitHub machine, no container" };
export const LIES = new Set(["Silent lie", "Quiet lie"]);


let source = null, DATA = null;
/** Give a function that returns the parsed data/commands.json (or the short copy of the site). */
export function useSource(f) { source = f; DATA = null; EXACT = null; }
export function data() {
  if (!DATA) {
    const doc = source();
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
export const systemName = (env) => ENV_NAMES[env] || env;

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
export function bestCure(entries) {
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
        fault_description: e.fault_description, said_0: `${e.lies} of ${e.runs}`, documented: e.documented, cure: c ? cureData(c) : null,
        check_note: c ? (same.find((x) => x.check_note) || {}).check_note || null : null });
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
        if (e.check_note) lines.push(`  note: ${e.check_note}`);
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
