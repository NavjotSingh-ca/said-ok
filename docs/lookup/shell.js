// Copy of bin/shell.mjs, made by tools/build_site.py.
// A small shell command line reader. It never runs anything.
//
//   tokenize(text)  words, redirects and operators; quotes, $( ), ${ }, here-documents and comments are read
//   tree(text)      the line as a tree: lists of pipelines of commands, loops, if, case, groups, functions
//   parse(text)     the same, flattened to a list of simple commands
//   program(argv)   the program a simple command runs, past sudo, env, time, timeout ...
//
// It reads what people paste: it never throws, and it always ends.

const OPS = ["&&", "||", ";;&", ";;", ";&", "|&", "|", ";", "&", "\n", "(", ")"];
const MAX_DEPTH = 40;

// The index just after the quote, $( ) or ${ } that starts at i.
function skipSingle(s, i) { const j = s.indexOf("'", i + 1); return j < 0 ? s.length : j + 1; }
function skipDollarSingle(s, i) {           // $'...' with \' inside
  let j = i + 2;
  while (j < s.length && s[j] !== "'") j += s[j] === "\\" ? 2 : 1;
  return Math.min(j + 1, s.length);
}
function skipDouble(s, i) {
  let j = i + 1;
  while (j < s.length && s[j] !== '"') {
    if (s[j] === "\\") j += 2;
    else if (s[j] === "$" && s[j + 1] === "(") j = skipParen(s, j + 1);
    else if (s[j] === "$" && s[j + 1] === "{") j = skipBrace(s, j + 1);
    else j++;
  }
  return Math.min(j + 1, s.length);
}
function skipNested(s, i, open, close) {
  let depth = 0, j = i;
  while (j < s.length) {
    const c = s[j];
    if (c === "\\") { j += 2; continue; }
    if (c === "'") { j = skipSingle(s, j); continue; }
    if (c === '"') { j = skipDoubleFlat(s, j); continue; }
    if (c === "#" && open === "(" && /\s/.test(s[j - 1] || "") && s[j - 2] !== "$") {   // a comment inside $( )
      const nl = s.indexOf("\n", j);
      if (nl < 0) return s.length;
      j = nl; continue;
    }
    if (c === "<" && open === "(" && s[j + 1] === "<" && s[j + 2] !== "<" && s[j - 1] !== "<") {   // skip the text of a here-document
      const m = /<<(-?)[ \t]*(?:'([^'\n]*)'|"([^"\n]*)"|\\?([^\s;&|<>()]+))[^\n]*\n/y;
      m.lastIndex = j;
      const h = m.exec(s);
      if (h) {
        const end = h[2] ?? h[3] ?? h[4];
        let at = j + h[0].length;
        while (at < s.length) {
          let nl = s.indexOf("\n", at);
          if (nl < 0) nl = s.length;
          const line = s.slice(at, nl).replace(/\r$/, "");
          const text = h[1] ? line.replace(/^\t+/, "") : line;
          if (text === end) { at = nl; break; }
          if (text.startsWith(end) && /^\s*\)/.test(text.slice(end.length))) { at += line.indexOf(end) + end.length; break; }
          at = nl + 1;
        }
        j = Math.min(at, s.length); continue;
      }
    }
    if (c === open) depth++;
    else if (c === close && --depth === 0) return j + 1;
    j++;
  }
  return s.length;
}
// Inside $( ) or ${ }, a double quote ends at the next plain double quote that is not in a deeper $( ).
let nesting = 0;
function skipDoubleFlat(s, i) {
  if (nesting > MAX_DEPTH) { const j = s.indexOf('"', i + 1); return j < 0 ? s.length : j + 1; }
  nesting++;
  try { return skipDouble(s, i); } finally { nesting--; }
}
const skipParen = (s, i) => skipNested(s, i, "(", ")");
const skipBrace = (s, i) => skipNested(s, i, "{", "}");

const RE_REDIRECT = /(\d*)(&>>|&>|<<<|<<-|<<|<>|<&|<|>>|>\||>&|>)/y;

export function tokenize(src) {
  const out = [];
  const heredocs = [];       // waiting for the end of the line
  let i = 0, cur = "", quoted = false, has = false, subs = [];
  const push = () => {
    if (has) out.push({ t: "w", v: cur, q: quoted, subs });
    cur = ""; quoted = false; has = false; subs = [];
  };
  // At the start of a command, "[[" and "((" have rules of their own.
  const atStart = () => {
    const p = out[out.length - 1];
    return !p || p.t === "o" || (p.t === "w" && !p.q && /^(if|elif|while|until|then|else|do|for|!|\{|time)$/.test(p.v));
  };
  const sub = (from, to) => { subs.push(src.slice(from, to)); };
  while (i < src.length) {
    const c = src[i];
    if (c === "\\" && i + 1 < src.length) {
      if (src[i + 1] === "\n") { i += 2; continue; }
      cur += src[i + 1]; has = true; i += 2; continue;
    }
    if (c === "'") { const j = skipSingle(src, i); cur += src.slice(i + 1, src[j - 1] === "'" && j - 1 > i ? j - 1 : j); quoted = true; has = true; i = j; continue; }
    if (c === "$" && src[i + 1] === "'") { const j = skipDollarSingle(src, i); cur += src.slice(i + 2, Math.max(i + 2, j - 1)); quoted = true; has = true; i = j; continue; }
    if (c === '"') {
      const end = skipDouble(src, i);
      let j = i + 1;
      const stop = src[end - 1] === '"' && end - 1 > i ? end - 1 : end;
      while (j < stop) {
        if (src[j] === "\\" && '"\\$`\n'.includes(src[j + 1])) { if (src[j + 1] !== "\n") cur += src[j + 1]; j += 2; continue; }
        if (src[j] === "$" && src[j + 1] === "(") {
          const k = Math.min(skipParen(src, j + 1), stop);
          if (src[j + 2] !== "(") sub(j + 2, k - 1);
          cur += src.slice(j, k); j = k; continue;
        }
        if (src[j] === "`") {
          let k = src.indexOf("`", j + 1);
          if (k < 0 || k > stop) k = stop;
          sub(j + 1, k); cur += "$(" + src.slice(j + 1, k) + ")"; j = k + 1; continue;
        }
        cur += src[j]; j++;
      }
      quoted = true; has = true; i = end; continue;
    }
    if (c === "$" && src[i + 1] === "(") {
      const j = skipParen(src, i + 1);
      if (src[i + 2] !== "(") sub(i + 2, j - 1);
      cur += src.slice(i, j); has = true; i = j; continue;
    }
    if (c === "$" && src[i + 1] === "{") { const j = skipBrace(src, i + 1); cur += src.slice(i, j); has = true; i = j; continue; }
    if (c === "`") {
      const j = src.indexOf("`", i + 1);
      const end = j < 0 ? src.length : j;
      sub(i + 1, end); cur += "$(" + src.slice(i + 1, end) + ")"; has = true; i = end + 1; continue;
    }
    if (c === "#" && !has) { const j = src.indexOf("\n", i); i = j < 0 ? src.length : j; continue; }
    if (c === " " || c === "\t" || c === "\r") { push(); i++; continue; }
    if ((c === "<" || c === ">") && src[i + 1] === "(" ) {        // <(cmd) is a word
      const j = skipParen(src, i + 1);
      sub(i + 2, j - 1); cur += src.slice(i, j); has = true; i = j; continue;
    }
    if (!has && atStart() && (src.startsWith("((", i) || (src.startsWith("[[", i) && /\s/.test(src[i + 2] || "")))) {
      const close = c === "(" ? "))" : "]]";
      let j = i + 2;
      while (j < src.length && !src.startsWith(close, j)) {
        if (src[j] === "\\") j += 2;
        else if (src[j] === "'") j = skipSingle(src, j);
        else if (src[j] === '"') j = skipDouble(src, j);
        else if (src[j] === "$" && src[j + 1] === "(") { const k = skipParen(src, j + 1); if (src[j + 2] !== "(") sub(j + 2, k - 1); j = k; }
        else j++;
      }
      const end = Math.min(j + 2, src.length), kept = subs;
      out.push({ t: "w", v: c === "(" ? "((" : "[[", q: false, subs: [] });
      out.push({ t: "w", v: src.slice(i + 2, Math.min(j, src.length)), q: true, subs: kept });
      subs = []; i = end; continue;
    }
    // redirects: [n]>, >>, <, 2>&1, &>
    RE_REDIRECT.lastIndex = i;
    const rm = c === "<" || c === ">" || c === "&" || (!has && c >= "0" && c <= "9") ? RE_REDIRECT.exec(src) : null;
    if (rm && (!has || (rm[1] === "" && /^\d+$/.test(cur) && !quoted) || rm[1] === "")) {
      let fd = rm[1];
      if (has && /^\d+$/.test(cur) && !quoted && !fd) { fd = cur; cur = ""; has = false; }
      push();
      const tok = { t: "r", op: rm[2] === "<<-" ? "<<" : rm[2], fd };
      out.push(tok);
      i += rm[0].length;
      if (tok.op === "<<") {
        const dm = /[ \t]*(?:'([^'\n]*)'|"([^"\n]*)"|([^\s;&|<>()]+))/y;
        dm.lastIndex = i;
        const d = dm.exec(src);
        if (d) heredocs.push({ end: (d[1] ?? d[2] ?? d[3]).replace(/\\/g, ""), tabs: rm[2] === "<<-", tok });
      }
      continue;
    }
    if (c === "(" && has) {
      if (/^\(\s*\)/.test(src.slice(i, i + 20))) {   // name() starts a function
        out.push({ t: "fn", v: cur }); cur = ""; has = false; quoted = false; subs = [];
        i = src.indexOf(")", i) + 1; continue;
      }
      const j = skipParen(src, i); cur += src.slice(i, j); i = j; continue;      // a=(x y), @(a|b)
    }
    const op = OPS.find((o) => src.startsWith(o, i));
    if (op) {
      push();
      if (op === "(") {
        const p = out[out.length - 1], m = /^\(\s*\)/.exec(src.slice(i, i + 20));
        if (m && p && p.t === "w") { out.pop(); out.push({ t: "fn", v: p.v }); i += m[0].length; continue; }
      }
      out.push({ t: "o", v: op }); i += op.length;
      if (op === "\n") while (heredocs.length) {     // skip the text of here-documents: it is data, not commands
        const h = heredocs.shift();
        const body = [];
        while (i < src.length) {
          let nl = src.indexOf("\n", i);
          if (nl < 0) nl = src.length;
          const line = src.slice(i, nl).replace(/\r$/, "");
          i = nl + 1;
          if ((h.tabs ? line.replace(/^\t+/, "") : line) === h.end) break;
          body.push(line);
        }
        h.tok.body = body.join("\n");
        i = Math.min(i, src.length);
      }
      continue;
    }
    cur += c; has = true; i++;
  }
  push();
  return out;
}

// ---- the tree

const STRAY = new Set(["then", "do", "done", "fi", "else", "elif", "esac", "}", "in"]);

export function tree(src) {
  const toks = tokenize(src);
  let i = 0, depth = 0;
  const op = (v) => toks[i] && toks[i].t === "o" && (v === undefined || toks[i].v === v);
  const word = (v) => toks[i] && toks[i].t === "w" && !toks[i].q && toks[i].v === v;
  const newlines = () => { while (op("\n")) i++; };

  function list(stops, stopOps = []) {
    const items = [];
    let join = null;
    while (i < toks.length) {
      if (op("\n") || op(";")) { i++; if (join !== "&&" && join !== "||") join = items.length ? ";" : join; continue; }
      if (op() && stopOps.includes(toks[i].v)) break;
      if (toks[i].t === "w" && !toks[i].q && stops.includes(toks[i].v)) break;
      const p = pipeline(stops);
      const it = { join, bg: false, neg: p.neg, cmds: p.cmds };
      if (p.cmds.length) items.push(it);
      join = ";";
      if (op("&&") || op("||")) { join = toks[i].v; i++; }
      else if (op("&")) { it.bg = true; join = "&"; i++; }
    }
    return items;
  }
  function pipeline(stops) {
    let neg = false;
    while (word("!")) { neg = !neg; i++; }
    const cmds = [];
    for (;;) {
      const c = command(stops);
      if (c) cmds.push(c);
      if (op("|") || op("|&")) { i++; newlines(); continue; }
      break;
    }
    return { neg, cmds };
  }
  function redirects(node) {
    while (i < toks.length) {
      if (toks[i].t === "r") {
        const r = toks[i++];
        let target = "", subs = [];
        if (toks[i] && toks[i].t === "w") { target = toks[i].v; subs = toks[i].subs; i++; }
        node.redirects.push({ op: r.op, fd: r.fd, target, body: r.body });
        node.subs.push(...subs);
      } else break;
    }
    return node;
  }
  const make = (type, extra) => ({ type, redirects: [], subs: [], ...extra });

  function command(stops) {
    if (depth > MAX_DEPTH) { i = toks.length; return null; }
    depth++;
    try { return command2(stops); } finally { depth--; }
  }
  function command2(stops) {
    const tk = toks[i];
    if (!tk) return null;
    if (tk.t === "fn") { i++; newlines(); return make("function", { name: tk.v, body: [{ join: null, cmds: [command(stops)].filter(Boolean) }] }); }
    if (tk.t === "o") {
      if (tk.v === "(") {
        i++;
        const body = list([], [")"]);
        if (op(")")) i++;
        return redirects(make("group", { subshell: true, body }));
      }
      if (["&&", "||", "|", "|&", "&", ";", "\n"].includes(tk.v)) { if (tk.v === "&&" || tk.v === "||" || tk.v === "&") i++; return null; }
      i++;                                    // a stray ")" or ";;"
      return null;
    }
    if (tk.t === "w" && !tk.q) {
      switch (tk.v) {
        case "{": {
          i++;
          const body = list(["}"]);
          if (word("}")) i++;
          return redirects(make("group", { subshell: false, body }));
        }
        case "if": {
          i++;
          const arms = [];
          let other = null;
          let cond = list(["then"]);
          for (;;) {
            if (word("then")) i++;
            arms.push({ cond, body: list(["elif", "else", "fi"]) });
            if (word("elif")) { i++; cond = list(["then"]); continue; }
            if (word("else")) { i++; other = list(["fi"]); }
            break;
          }
          if (word("fi")) i++;
          return redirects(make("if", { arms, other }));
        }
        case "for": case "select": {
          i++;
          const header = [], subs = [];
          while (i < toks.length && toks[i].t !== "o" && !word("do")) { header.push(toks[i].v); subs.push(...(toks[i].subs || [])); i++; }
          while (op(";") || op("\n")) i++;
          if (word("do")) i++;
          const body = list(["done"]);
          if (word("done")) i++;
          const n = make("loop", { kind: tk.v, header, cond: [], body });
          n.subs.push(...subs);
          return redirects(n);
        }
        case "while": case "until": {
          i++;
          const cond = list(["do"]);
          if (word("do")) i++;
          const body = list(["done"]);
          if (word("done")) i++;
          return redirects(make("loop", { kind: tk.v, header: [], cond, body }));
        }
        case "case": {
          i++;
          const n = make("case", { arms: [] });
          while (i < toks.length && !word("in") && !op()) { n.subs.push(...(toks[i].subs || [])); i++; }
          newlines();
          if (word("in")) i++;
          for (;;) {
            while (op("\n") || op(";") || op(";;") || op(";&") || op(";;&")) i++;
            if (i >= toks.length || word("esac")) break;
            while (i < toks.length && !op(")")) i++;      // the pattern
            if (op(")")) i++;
            n.arms.push(list(["esac"], [";;", ";&", ";;&"]));
          }
          if (word("esac")) i++;
          return redirects(n);
        }
        case "function": {
          i++;
          const name = toks[i] ? toks[i].v : "";
          i++; newlines();
          return make("function", { name, body: [{ join: null, cmds: [command(stops)].filter(Boolean) }] });
        }
        case "coproc": i++; return make("coproc", { body: [{ join: null, cmds: [command(stops)].filter(Boolean) }] });
      }
      if (STRAY.has(tk.v)) { i++; return null; }
    }
    const n = make("simple", { argv: [], quoted: [] });
    while (i < toks.length) {
      const t = toks[i];
      if (t.t === "w") {
        if (n.argv.length === 0 && n.redirects.length === 0 && !t.q && stops.includes(t.v)) break;
        n.argv.push(t.v); n.quoted.push(t.q); n.subs.push(...t.subs); i++;
        if (!t.q && t.v === "time" && n.argv.length === 1 && toks[i] && !toks[i].q && /^(\{|if|for|while|until)$/.test(toks[i].v)) return command(stops);
      } else if (t.t === "r") redirects(n);
      else break;
    }
    return n;
  }
  const all = [];
  while (i < toks.length) {               // a stray word that ends a list never ends the whole text
    const at = i;
    all.push(...list([]));
    if (i === at) i++;
  }
  return all;
}

// The tree flattened to simple commands. Loops leave "for ..." and "done" in the list.
export function parse(src) {
  const commands = [];
  let nextPipe = 0;
  const walk = (items, loop, header) => {
    for (const it of items) {
      const pipe = nextPipe++;
      it.cmds.forEach((c, pos) => {
        const base = { redirects: c.redirects, joinBefore: pos ? "|" : it.join, pipe, pipePos: pos, pipeSize: it.cmds.length, loop, header: !!header };
        if (c.type === "simple") commands.push({ argv: c.argv, subs: c.subs, ...base });
        else if (c.type === "loop") {
          commands.push({ argv: [c.kind, ...c.header], subs: c.subs, ...base, redirects: [], loop: c.kind, header: true });
          walk(c.cond, c.kind, true); walk(c.body, c.kind, false);
          commands.push({ argv: ["done"], subs: [], ...base, loop: null });
        } else if (c.type === "if") { for (const a of c.arms) { walk(a.cond, loop, header); walk(a.body, loop, header); } if (c.other) walk(c.other, loop, header); }
        else if (c.type === "case") c.arms.forEach((a) => walk(a, loop, header));
        else walk(c.body, loop, header);
      });
    }
  };
  walk(tree(src), null, false);
  return commands;
}

// ---- which program runs

// Words that run another program: the letters of their options that take a value, and how many
// plain words come before the program (timeout 10 curl ...).
const WRAPPERS = {
  sudo: { v: "ugpCTRDhrtU", l: ["--user", "--group", "--prompt", "--chdir", "--host"] }, doas: { v: "uC" },
  env: { v: "uC", l: ["--unset", "--chdir"] }, time: { v: "fo", l: ["--format", "--output"] }, nohup: {},
  nice: { v: "n", l: ["--adjustment"] }, ionice: { v: "cn", l: ["--class", "--classdata"] }, command: {}, builtin: {}, exec: { v: "a" },
  stdbuf: { v: "ioe", l: ["--input", "--output", "--error"] }, chronic: {}, setsid: {}, unbuffer: {},
  timeout: { v: "ks", l: ["--kill-after", "--signal"], words: 1 }, gosu: { words: 1 }, "su-exec": { words: 1 },
  RUN: {},   // a line copied from a Dockerfile
};

const SAME_PROGRAM = { nodejs: "node", python: "python3", pip3: "pip", batcat: "bat", fdfind: "fd", libreoffice: "soffice", "redis-cli.exe": "redis-cli" };

/** One name for the names a program goes by: python3.12 and python are python3. */
export function canonical(name) {
  if (/^python3?(\.\d+)?$/.test(name)) return "python3";
  if (/^pip3?(\.\d+)?$/.test(name)) return "pip";
  if (/^lua5?(\.\d+)?$/.test(name)) return "lua";
  return SAME_PROGRAM[name] || name;
}

export function program(argv) {
  let i = 0;
  while (i < argv.length && /^--[a-z]/.test(argv[i])) i++;       // --mount=... from a Dockerfile's RUN
  while (i < argv.length) {
    const a = argv[i];
    if (/^[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\]+)?\+?=/.test(a)) { i++; continue; }
    const base = a.split("/").pop();
    const w = Object.hasOwn(WRAPPERS, base) ? WRAPPERS[base] : null;
    if (w) {
      if (base === "command" && /^-[pvV]*[vV]/.test(argv[i + 1] || "")) return { name: "command", args: argv.slice(i + 1), index: i };
      let j = i + 1;
      while (j < argv.length && argv[j].startsWith("-") && argv[j] !== "-") {
        const o = argv[j++];
        if (o === "--") break;
        if (o.startsWith("--")) { if ((w.l || []).includes(o)) j++; continue; }
        // the last letter takes a value and nothing is attached to it: the next word is the value
        const k = [...o.slice(1)].findIndex((x) => (w.v || "").includes(x));
        if (k >= 0 && k === o.length - 2) j++;
      }
      j += w.words || 0;
      if (j >= argv.length && ["env", "time", "sudo"].includes(base)) return { name: base, args: argv.slice(i + 1), index: i };
      i = j;
      continue;
    }
    break;
  }
  if (i >= argv.length) return { name: "", args: [], index: i };
  let name = argv[i].split("/").pop().replace(/\.exe$/i, "");
  let args = argv.slice(i + 1);
  // python3 -m pip and python3 -m pytest are pip and pytest
  if (/^python[\d.]*$/.test(name) && args[0] === "-m" && /^(pip|pytest)$/.test(args[1] || "")) { name = args[1]; args = args.slice(2); }
  return { name, args, index: i };
}

// Does a short or long option appear? Handles clusters like -sSfL.
// `valued` lists the letters that take a value: after one of them the rest of the word is its value (-ofile).
export function hasFlag(args, short, long, valued = "") {
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--") break;
    if (long && long.some((l) => a === l || a.startsWith(l + "="))) return true;
    if (!/^-[^-]/.test(a)) continue;
    const letters = a.slice(1);
    for (let k = 0; k < letters.length; k++) {
      if (short && short.includes(letters[k])) return true;
      if (valued.includes(letters[k])) { if (k === letters.length - 1) i++; break; }
    }
  }
  return false;
}

// What a `set` command turns on or off: set -euo pipefail, set +e. Changes `o`.
export function applySet(name, args, o) {
  const on = (opt, v) => { if (opt === "pipefail" || opt === "PIPE_FAIL") o.pipefail = v; if (opt === "errexit") o.errexit = v; };
  if (name === "setopt") { for (const a of args) on(a.toLowerCase().replace("_", ""), true); return; }
  for (let j = 0; j < args.length; j++) {
    const m = /^([-+])([A-Za-z]+)$/.exec(args[j]);
    if (!m) break;
    const v = m[1] === "-";
    if (m[2].includes("e")) o.errexit = v;
    if (m[2].endsWith("o")) on(args[++j] || "", v);
  }
}

// The inner command line of `bash -c '...'` or `sh -c '...'`, if any, and what its options turn on.
export function innerScript(argv) {
  const p = program(argv);
  if (!["bash", "sh", "dash", "zsh", "ash", "ksh", "fish"].includes(p.name) && !(p.name === "busybox" && ["sh", "ash"].includes(p.args[0]))) return null;
  const args = p.name === "busybox" ? p.args.slice(1) : p.args;
  const options = { errexit: false, pipefail: false };
  for (let k = 0; k < args.length; k++) {
    const a = args[k];
    if (!/^[-+]/.test(a) || a === "--") return null;
    if (a.startsWith("--")) continue;
    if (a.includes("e")) options.errexit = a[0] === "-";
    let next = k + 1;
    if (a.includes("o")) { if (args[next] === "pipefail") options.pipefail = a[0] === "-"; if (args[next] === "errexit") options.errexit = a[0] === "-"; next++; }
    if (a.includes("c")) return args[next] === undefined ? null : { shell: p.name, script: args[next], options };
    k = next - 1;
  }
  return null;
}
