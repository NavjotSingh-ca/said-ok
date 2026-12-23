// A small shell command line reader. It never runs anything.
// It turns `cmd1 a | cmd2 > out && for f in *; do x "$f"; done` into a list of
// simple commands, and notes the shapes that matter: pipes, loops, `;`, `$( )`,
// redirects, and `set -e` / `set -o pipefail`.

const OPS = ["&&", "||", ";;", "|&", "|", ";", "&", "\n", "(", ")"];

export function tokenize(src) {
  const out = [];
  let i = 0, cur = "", quoted = false, has = false;
  const push = () => { if (has) out.push({ t: "w", v: cur, q: quoted }); cur = ""; quoted = false; has = false; };
  while (i < src.length) {
    const c = src[i];
    if (c === "\\" && i + 1 < src.length) {
      if (src[i + 1] === "\n") { i += 2; continue; }
      cur += src[i + 1]; has = true; i += 2; continue;
    }
    if (c === "'") {
      const j = src.indexOf("'", i + 1);
      const end = j < 0 ? src.length : j;
      cur += src.slice(i + 1, end); quoted = true; has = true; i = end + 1; continue;
    }
    if (c === '"') {
      let j = i + 1, s = "";
      while (j < src.length && src[j] !== '"') {
        if (src[j] === "\\" && j + 1 < src.length && '"\\$`'.includes(src[j + 1])) { s += src[j + 1]; j += 2; continue; }
        s += src[j]; j++;
      }
      cur += s; quoted = true; has = true; i = j + 1; continue;
    }
    if (c === "$" && src[i + 1] === "(") {
      // keep $( ... ) as one word, remembering it is a command substitution
      let depth = 0, j = i + 1;
      for (; j < src.length; j++) {
        if (src[j] === "(") depth++;
        else if (src[j] === ")") { depth--; if (depth === 0) break; }
      }
      cur += src.slice(i, j + 1); has = true; i = j + 1; continue;
    }
    if (c === "`") {
      const j = src.indexOf("`", i + 1);
      const end = j < 0 ? src.length : j;
      cur += "$(" + src.slice(i + 1, end) + ")"; has = true; i = end + 1; continue;
    }
    if (c === "#" && !has) { // comment to end of line
      const j = src.indexOf("\n", i);
      i = j < 0 ? src.length : j; continue;
    }
    if (c === " " || c === "\t") { push(); i++; continue; }
    // redirections: [n]>, >>, <, 2>&1, &>
    const rm = /^(\d*)(>>|>\||>&|<<<|<<|<>|>|<|&>>|&>)/.exec(src.slice(i));
    if (rm && (!has || /^\d+$/.test(cur))) {
      const fd = has ? cur : rm[1];
      cur = ""; has = false;
      out.push({ t: "r", op: rm[2], fd: fd || "" });
      i += rm[0].length - (has ? 0 : 0);
      if (rm[1] && !fd) i += 0;
      continue;
    }
    const op = OPS.find((o) => src.startsWith(o, i));
    if (op) { push(); out.push({ t: "o", v: op }); i += op.length; continue; }
    cur += c; has = true; i++;
  }
  push();
  return out;
}

// Group tokens into simple commands, joined by operators.
export function parse(src) {
  const toks = tokenize(src);
  const commands = [];   // { argv, redirects, joinBefore, inPipe, pipeIndex, loop }
  let cur = null, join = null, pipeId = 0, pipePos = 0, loopDepth = 0, loopKind = null, inHeader = false;
  const start = () => { cur = { argv: [], redirects: [], joinBefore: join, pipe: pipeId, pipePos, loop: loopDepth > 0 && !inHeader ? loopKind : null, header: inHeader }; };
  start();
  const finish = () => { if (cur.argv.length || cur.redirects.length) commands.push(cur); };
  for (let k = 0; k < toks.length; k++) {
    const tk = toks[k];
    if (tk.t === "w") {
      // loop keywords at the start of a command
      if (!cur.argv.length && !tk.q && (tk.v === "for" || tk.v === "while" || tk.v === "until")) {
        loopDepth++; loopKind = tk.v; cur.loop = tk.v; cur.argv.push(tk.v); inHeader = true; continue;
      }
      if (!cur.argv.length && !tk.q && tk.v === "done") { loopDepth = Math.max(0, loopDepth - 1); cur.argv.push("done"); cur.loop = null; continue; }
      if (!cur.argv.length && !tk.q && tk.v === "do") { inHeader = false; cur.header = false; if (loopDepth > 0) cur.loop = loopKind; continue; }
      if (!cur.argv.length && !tk.q && (tk.v === "then" || tk.v === "else" || tk.v === "{" || tk.v === "}")) continue;
      cur.argv.push(tk.v);
    } else if (tk.t === "r") {
      const target = toks[k + 1] && toks[k + 1].t === "w" ? toks[++k].v : "";
      cur.redirects.push({ op: tk.op, fd: tk.fd, target });
    } else if (tk.t === "o") {
      finish();
      if (tk.v === "|" || tk.v === "|&") { pipePos++; join = "|"; }
      else { pipeId++; pipePos = 0; join = tk.v === "\n" ? ";" : tk.v; }
      start();
      if (tk.v === "|" || tk.v === "|&") cur.joinBefore = "|";
    }
  }
  finish();
  // number of commands in each pipe
  const sizes = {};
  for (const c of commands) sizes[c.pipe] = (sizes[c.pipe] || 0) + 1;
  for (const c of commands) c.pipeSize = sizes[c.pipe];
  return commands;
}

const WRAPPERS = new Set(["sudo", "env", "time", "nohup", "nice", "ionice", "command", "exec", "doas", "stdbuf", "chronic"]);

// The program a simple command runs, skipping VAR=value, sudo, env, time, timeout 10 ...
export function program(argv) {
  let i = 0;
  while (i < argv.length) {
    const a = argv[i];
    if (/^[A-Za-z_][A-Za-z0-9_]*=/.test(a)) { i++; continue; }
    if (WRAPPERS.has(a)) {
      i++;
      while (i < argv.length && argv[i].startsWith("-")) i++;
      continue;
    }
    if (a === "timeout") { i++; while (i < argv.length && argv[i].startsWith("-")) i++; i++; continue; }
    break;
  }
  if (i >= argv.length) return { name: "", args: [], index: i };
  const name = argv[i].split("/").pop();
  return { name, args: argv.slice(i + 1), index: i };
}

// Does a short or long option appear? Handles clusters like -sSfL.
export function hasFlag(args, short, long) {
  for (const a of args) {
    if (a === "--") break;
    if (long && long.some((l) => a === l || a.startsWith(l + "="))) return true;
    if (short && /^-[A-Za-z0-9]+$/.test(a) && !a.startsWith("--") && short.some((s) => a.slice(1).includes(s))) return true;
  }
  return false;
}

// What the whole line turns on before the given command index: set -e, pipefail.
export function shellOptions(commands, upto) {
  const o = { errexit: false, pipefail: false };
  for (let i = 0; i < upto && i < commands.length; i++) {
    const p = program(commands[i].argv);
    if (p.name !== "set") continue;
    const a = p.args;
    for (let j = 0; j < a.length; j++) {
      if (/^-[a-z]*e/.test(a[j])) o.errexit = true;
      if (a[j] === "-o" && a[j + 1] === "pipefail") o.pipefail = true;
      if (/^-[a-z]*o$/.test(a[j]) && a[j + 1] === "pipefail") o.pipefail = true;
      if (a[j] === "-o" && a[j + 1] === "errexit") o.errexit = true;
    }
  }
  return o;
}

// The inner command line of `bash -c '...'` or `sh -c '...'`, if any.
export function innerScript(argv) {
  const p = program(argv);
  if (!["bash", "sh", "dash", "zsh", "ash"].includes(p.name)) return null;
  const k = p.args.findIndex((a) => a === "-c" || /^-[a-z]*c$/.test(a));
  if (k < 0 || k + 1 >= p.args.length) return null;
  return { shell: p.name, script: p.args[k + 1] };
}
