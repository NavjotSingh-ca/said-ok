// Copy of bin/rules.mjs, made by tools/build_site.py.
// Rules that connect a command line to tested cases. A rule never states a
// result itself: it names case ids, and every number comes from data/commands.json.
//
// `likely: true` marks faults that happen in ordinary work (a server error, a
// failing step in a pipe or loop). Only those make the Claude Code hook speak.

import { tree, program, canonical, hasFlag, applySet, innerScript } from "./shell.js";
import { sameForm, runsOwnProgram, CURL_VALUES } from "./forms.js";
import { PROGRAMS } from "./programs.generated.js";

export { sameForm };

// Programs that accept empty input happily, so a failure before them in a pipe is hidden.
const QUIET_SINKS = new Set(["gzip", "pigz", "xz", "bzip2", "zstd", "sort", "uniq", "tee", "cat", "sh", "bash", "dash",
  "head", "tail", "wc", "tr", "sed", "awk", "gawk", "cut", "base64", "psql", "mysql", "sqlite3", "redis-cli", "jq"]);

// Shell words and commands that do not fail in ordinary use, so they hide nothing.
const CANT_FAIL = new Set(["echo", "printf", ":", "true", "yes", "seq", "sleep", "break", "continue", "read", "getopts",
  "shift", "local", "export", "cd", "set", "setopt", "shopt", "test", "[", "[[", "((", "return", "exit", "unset", "declare", "typeset",
  "readonly", "wait", "trap", "source", ".", "alias", "umask", "pwd", "command", "type", "which", "hash", "let", "eval", "exec",
  "false", "kill", "clear", "date", "basename", "dirname", "whoami", "hostname", "nproc", "uname", "mktemp", "history", "pushd", "popd", "disown", "jobs", "ulimit"]);

const TO_NOWHERE = /^\/dev\/(null|stderr|stdout|tty|fd\/\d+)$/;
export function redirectsToFile(c) {
  return c.redirects.some((r) => (r.op === ">" || r.op === ">>" || r.op === ">|" || r.op === "&>" || r.op === "&>>") && r.target && !TO_NOWHERE.test(r.target) && (r.fd === "" || r.fd === "1"));
}

const nameOf = (c) => (c.type === "simple" ? canonical(program(c.argv).name) : "");
/** Every simple command inside a list, also in loops and groups. */
function* simples(items) {
  for (const it of items) for (const c of it.cmds) {
    if (c.type === "simple") yield c;
    else if (c.type === "if") { for (const a of c.arms) { yield* simples(a.cond); yield* simples(a.body); } if (c.other) yield* simples(c.other); }
    else if (c.type === "case") for (const a of c.arms) yield* simples(a);
    else if (c.type === "loop") { yield* simples(c.cond); yield* simples(c.body); }
    else yield* simples(c.body);
  }
}
function canFail(c) {
  if (c.type !== "simple") return c.type === "group" || c.type === "loop" ? [...simples([{ cmds: [c] }])].some(canFail) : false;
  const n = nameOf(c);
  if (!n || CANT_FAIL.has(n)) return false;
  if (n === "cat" && c.argv.length === 1) return false;       // cat <<EOF, or cat in the middle of a pipe
  return true;
}
/** Does this command look at the exit code of what came before it? */
const readsStatus = (c) => [...simples([{ cmds: [c] }])].some((x) => [...x.argv, ...x.subs].some((w) => /\$\?|PIPESTATUS|pipestatus|\$\{?status\b/.test(w)))
  || (c.type === "case" && c.subs.length > 0);
const label = (c) => {
  if (c.type === "simple") return program(c.argv).name;
  return { group: "{ ... }", loop: c.kind + " loop", if: "if", case: "case", function: c.name, coproc: "coproc" }[c.type];
};
const list = (names) => (names.length > 3 ? "an earlier command" : names.join(" or "));

/** What the rules find in a line: findings (each names tested cases) and notes (plain facts, not test results). */
export function analyze(line) {
  const out = { findings: [], notes: [], programs: [], defined: new Set() };
  const seen = new Set();
  const add = (f) => {
    const k = f.rule + ":" + (f.subject || "") + (f.rule === "tested" ? JSON.stringify(f.cmd.argv) : "");
    if (!seen.has(k)) { seen.add(k); out.findings.push(f); }
  };
  const note = (t) => { if (!out.notes.includes(t)) out.notes.push(t); };
  const t = tree(line);
  for (const c of functions(t)) out.defined.add(c.name);
  const shebang = /^\s*#!\s*\S*?(?:env\s+(?:-S\s+)?)?\/?(?:\w+\/)*(sh|dash|ash|bash|zsh|ksh|fish)\b([^\n]*)/.exec(line);
  const ctx = { errexit: false, pipefail: false, shell: shebang ? shebang[1] : "bash", top: true, depth: 0 };
  if (shebang) applySet("set", shebang[2].trim().split(/\s+/), ctx);
  walk(t, ctx, { add, note, out });
  // The same trap many times over is one answer, with a count.
  for (const rule of ["subst", "loop", "find-exec", "local-subst"]) {
    const same = out.findings.filter((f) => f.rule === rule);
    if (same.length < 2) continue;
    same[0].say += ` (${same.length} places on these lines.)`;
    if (same.some((f) => f.likely)) same[0].likely = true;
    out.findings = out.findings.filter((f) => f.rule !== rule || f === same[0]);
  }
  return out;
}
export const findings = (line) => analyze(line).findings;

function* functions(items) {
  for (const it of items) for (const c of it.cmds) {
    if (c.type === "function") { yield c; yield* functions(c.body); }
    else if (c.type === "if") { for (const a of c.arms) yield* functions(a.body); if (c.other) yield* functions(c.other); }
    else if (c.type === "case") for (const a of c.arms) yield* functions(a);
    else if (c.body) yield* functions(c.body);
  }
}

// `&&` and `||` join commands into chains; `;`, new lines and `&` separate chains.
function chains(items) {
  const out = [];
  for (const it of items) {
    if ((it.join === "&&" || it.join === "||") && out.length) out[out.length - 1].push(it);
    else out.push([it]);
  }
  return out;
}
const handled = (chain) => chain.some((it) => it.join === "||");

function walk(items, ctx, k) {
  const { add, note } = k;
  const all = chains(items);
  const lost = [];                       // pairs "a; b" where a's failure is lost

  all.forEach((chain, n) => {
    const next = all[n + 1];
    const nextReads = next && next[0].cmds.some(readsStatus);
    const guarded = handled(chain) || nextReads;

    for (const it of chain) {
      if (it.cmds.length > 1) pipe(it, ctx, guarded && nextReads, k);
      it.cmds.forEach((c, pos) => command(c, { ...ctx, item: it, pos, size: it.cmds.length }, k));
      // set -e and set -o pipefail hold from here on
      if (it.cmds.length === 1 && it.cmds[0].type === "simple") {
        const p = program(it.cmds[0].argv);
        if (p.name === "set" || p.name === "setopt") applySet(p.name, p.args, ctx);
      }
    }

    const last = chain[chain.length - 1];
    if (last.join === "||" && last.cmds.length === 1 && ["true", ":", "echo", "printf"].includes(nameOf(last.cmds[0])) && !next)
      note(`The line ends with "|| ${nameOf(last.cmds[0])}", so it ends with 0 whatever happens before it.`);
    if (last.bg && !next && [...simples([last])].some(canFail))
      note(`A command started with & gives back 0 at once. Its own result comes only from wait with its process id.`);

    // ---- x=$(cmd) followed by a use of x
    const only = chain.length === 1 && chain[0].cmds.length === 1 && chain[0].cmds[0].type === "simple" ? chain[0].cmds[0] : null;
    if (only && !ctx.errexit && next && next[0].join === ";" && !nextReads && only.argv.length && only.argv.every((a) => /^[A-Za-z_][A-Za-z0-9_]*=/.test(a))) {
      const a = only.argv.find((x) => /=\$\(/.test(x));
      const name = a && a.split("=")[0];
      const tested = next[0].cmds.some((c) => [...simples([{ cmds: [c] }])].some((x) => /^(\[|\[\[|test)$/.test(nameOf(x)) && x.argv.join(" ").includes(name)) || c.type === "case");
      const inner = only.subs.length ? tree(only.subs[0]) : [];
      if (a && !tested && [...simples(inner)].some(canFail)) add({
        rule: "subst", subject: name + "=$( )", names: [], lies: true, likely: true,
        say: "If the command inside $( ) fails, the variable is just empty and the next command runs anyway.",
        check: "put && after the assignment",
        cases: ["command-substitution--step-fails"],
      });
    }

    // ---- `a; b`: the status is b's
    if (next && next[0].join === ";" && !ctx.errexit && !guarded && !last.bg && ctx.top) {
      const c = chain[0].cmds.length === 1 ? chain[0].cmds[0] : last.cmds[last.cmds.length - 1];
      const after = next[0].cmds[0];
      const closes = ["exit", "return"].includes(nameOf(after)) && after.argv.length < 2;   // a bare "exit" keeps the status
      if (c.type === "simple" && canFail(c) && after.type === "simple" && nameOf(after) && !closes) lost.push({ a: label(c), b: label(after), last: n + 1 === all.length - 1 && next.length === 1 && next[0].cmds.length === 1 && !redirectsToFile(after) });
    }

    // ---- `a & wait`: wait without a job number always ends with 0
    if (only && nameOf(only) === "wait" && only.argv.length === 1) {
      const started = items.slice(0, items.indexOf(chain[0])).filter((x) => x.bg).flatMap((x) => x.cmds).filter(canFail).map(label);
      if (started.length) add({
        rule: "wait", subject: `${started.join(", ")} & wait`, names: started, lies: true, likely: false, whole: true,
        say: "wait without a process id always ends with 0, also when the background job failed.",
        check: "wait for each job by its process id: wait $!",
        cases: ["background-wait--step-fails"],
      });
    }
  });

  // "...; exit 1" at the end: these lines never end with 0.
  const end = all.length ? all[all.length - 1][0] : null, endCmd = end && end.cmds.length === 1 && end.cmds[0].type === "simple" ? program(end.cmds[0].argv) : { name: "" };
  const endsBad = ["exit", "return"].includes(endCmd.name) && /^[1-9]/.test(endCmd.args[0] || "") || all.length > 0 && all[all.length - 1].some((it) => it.join === "&&" && it.cmds[0].type === "simple" && /^exit [1-9]/.test(it.cmds[0].argv.join(" ")));
  if (lost.length && !endsBad) {
    const p = lost[0];
    const many = lost.length > 1;
    add({
      rule: "semicolon", subject: `${p.a}; ${p.b}`, names: [], lies: true,
      likely: !many && p.last && ["echo", "printf", "true", ":"].includes(p.b),
      say: many ? `${lost.length} times here, a command is followed by another one on a new line or after ';' without a check, for example ${p.a}, then ${p.b}. If it fails, that is lost.`
        : `With ';' or a new line the exit code is that of ${p.b}. If ${p.a} failed, that is lost.`,
      check: "use && instead of ;",
      cases: ["semicolon-then-echo--step-fails"],
    });
  }
}

// ---- pipes
const SHELL_PIPE = { sh: ["sh-pipe--step-fails", "sh"], dash: ["sh-pipe--step-fails", "sh"], ash: ["busybox-sh-pipe-cat-gzip--step-fails", "ash"],
  zsh: ["zsh-pipe-cat-gzip--step-fails", "zsh"], ksh: ["ksh-pipe-cat-gzip--step-fails", "ksh"], fish: ["fish-pipe-cat-gzip--step-fails", "fish"] };

// Pipes that were tested as such, with an error page from the server.
const HTTP = ["http-404", "http-403", "http-429", "http-login-page"];
const PIPE_CASES = { "curl | sh": HTTP.map((f) => "curl-sSL-pipe-sh--" + f), "curl | tar": HTTP.map((f) => "curl-pipe-tar--" + f),
  "wget | tar": HTTP.map((f) => "wget-qO-pipe-tar--" + f) };

function pipe(it, ctx, read, k) {
  if (ctx.pipefail || read) return;
  const { add, note } = k;
  const before = it.cmds.slice(0, -1).filter(canFail);
  if (!before.length) return;
  const last = it.cmds[it.cmds.length - 1], sink = nameOf(last), first = it.cmds[0];
  const names = [...new Set(before.map(label))];
  const subject = it.cmds.map((c) => label(c) || "$( )").join(" | ");
  const p1 = first.type === "simple" ? program(first.argv) : { args: [] };
  const from = nameOf(first);
  const curlFails = from === "curl" && hasFlag(p1.args, ["f"], ["--fail", "--fail-with-body"], CURL_VALUES);
  const toShell = ["sh", "bash", "dash"].includes(sink) && last.argv.length <= 3;
  if (it.cmds.length === 2 && from === "curl" && !curlFails && (toShell || sink === "tar")) {
    // Tested as such, and honest: the error page is not a script and not an archive.
    add({ rule: "exact-pipe", subject, names: ["curl", sink], lies: false, cases: PIPE_CASES[toShell ? "curl | sh" : "curl | tar"] });
    note(`In a pipe only the last command's exit code counts. If curl cannot reach the server at all, ${sink} gets nothing (not tested in this form).`);
    return;
  }
  if (it.cmds.length === 2 && ((from === "wget" && sink === "tar"))) {
    add({ rule: "exact-pipe", subject, names: ["wget", "tar"], lies: true, likely: false, say: "In a pipe, only the last command's exit code counts. macOS tar accepts empty input and says OK.", check: "set -o pipefail (before the pipe)", cases: PIPE_CASES["wget | tar"] });
    return;
  }
  if (!QUIET_SINKS.has(sink) || last.type !== "simple") {
    note(`In a pipe only the last command's exit code counts, so a failure of ${list(names)} is seen only if ${label(last) || "the last command"} fails too (this pipe is not tested). set -o pipefail makes it count.`);
    return;
  }
  let ids = [sink === "sort" ? "pipe-cat-sort--step-fails" : sink === "tee" ? "pipe-tee--step-fails" : "pipe-cat-gzip--step-fails"];
  if (from === "curl" && toShell) ids = ["curl-fsSL-pipe-bash--http-404"];
  else if (from === "pg_dump") ids = ["pg_dump-pipe-gzip--step-fails"];
  else if (from === "mysqldump") ids = ["mysqldump-pipe-gzip--step-fails"];
  else if (from === "zcat" && sink === "sort") ids = ["zcat-pipe-sort--input-cut", "zcat-pipe-sort--input-byte-changed"];
  else if (Object.hasOwn(SHELL_PIPE, ctx.shell)) ids = [SHELL_PIPE[ctx.shell][0]];
  else if (ctx.errexit) ids = ["set-e-pipe--step-fails"];
  const noPipefail = ["sh", "dash"].includes(ctx.shell);
  // What helped for "cat data.txt | gzip" (no pipe at all) is no help for another pipe in sh.
  const noCure = noPipefail && ids[0].startsWith("sh-pipe") && !(from === "cat" && sink === "gzip");
  add({
    rule: "pipe", subject, names: it.cmds.map(nameOf).filter(Boolean), lies: true,
    likely: redirectsToFile(last) || ["tee", "sh", "bash"].includes(sink),
    say: `In a pipe, only the last command's exit code counts. If ${list(names)} fails, the line can still end with 0.` +
      (ctx.errexit ? " set -e does not change this." : "") +
      (noPipefail ? " sh on Debian and Ubuntu does not know set -o pipefail." : "") +
      (from === "curl" && !curlFails ? " And without -f, curl does not even count a 404 page as a failure." : ""),
    check: noCure ? "run it with bash and set -o pipefail" : "set -o pipefail (before the pipe)",
    no_cure: noCure,
    cases: ids,
  });
}


// ---- one command

function command(c, ctx, k) {
  const { add } = k;
  const inside = { ...ctx, top: false };
  // commands inside $( ) and <( ): their own pipes and programs are looked at too
  if (ctx.depth < 3) for (const s of c.subs) walk(tree(s), { ...inside, errexit: false, depth: ctx.depth + 1 }, quieter(k));
  if (c.type === "simple") {
    // bash -c '...' and sh -c '...': look inside too
    const inner = innerScript(c.argv);
    if (inner && ctx.depth < 3) walk(tree(inner.script), { ...ctx, ...inner.options, shell: inner.shell === "busybox" ? "ash" : inner.shell, top: true, depth: ctx.depth + 1 }, k);
    return simple(c, ctx, k);
  }
  if (c.type === "loop") {
    walk(c.cond, inside, k);
    loop(c, ctx, k);
    return walk(c.body, { ...inside }, k);
  }
  if (c.type === "if") {
    for (const a of c.arms) { walk(a.cond, { ...inside }, k); walk(a.body, inside, k); }
    if (c.other) walk(c.other, inside, k);
    return;
  }
  if (c.type === "case") { for (const a of c.arms) walk(a, { ...inside }, k); return; }
  if (c.type === "function") return walk(c.body, { ...inside, errexit: ctx.errexit }, k);
  if (c.type === "group") return walk(c.body, { ...ctx, top: ctx.top && ctx.item.join !== "||" }, k);
  walk(c.body, inside, k);
  void add;
}
/** Findings inside $( ) are shown, but they do not make the hook speak. */
const quieter = (k) => ({ ...k, add: (f) => k.add({ ...f, likely: false }) });

function loop(c, ctx, { add }) {
  if (!["for", "while"].includes(c.kind) || ctx.errexit) return;
  // Only the loops we tested: "for x in ..." and "while read x". A loop that waits (while ! ping ...) is another job.
  if (c.kind === "while" && ![...simples(c.cond)].some((x) => nameOf(x) === "read")) return;
  const body = [...simples(c.body)];
  if (c.body.some((it) => it.cmds.some((x) => x.type === "case"))) return;
  const guarded = body.some(readsStatus1) || hasOr(c.body);
  if (guarded || !body.some(canFail)) return;
  add({
    rule: "loop", subject: c.kind + " loop", names: [], lies: true, likely: ctx.depth === 0 || ctx.top,
    say: `A ${c.kind} loop ends with the exit code of its last command. A failure in an earlier round is lost.`,
    check: "add || exit 1 after the command inside the loop, or set -e before it",
    cases: c.kind === "for" ? ["for-loop-gzip--step-fails"] : ["while-read-gzip--step-fails"],
  });
}
const readsStatus1 = (x) => readsStatus(x);
const hasOr = (items) => items.some((it) => it.join === "||" || it.cmds.some((c) => c.type === "if" ? [...c.arms.map((a) => a.body), c.other || []].some(hasOr) : c.body ? hasOr(c.body) : false));

function simple(c, ctx, { add: addAny, note, out }) {
  const p = program(c.argv), name = canonical(p.name), a = [...p.args];
  if (!name) return;
  if (!out.programs.includes(p.name)) out.programs.push(p.name);
  // The form rules read the pipe position from the command itself.
  const cmd = { argv: c.argv, redirects: c.redirects, pipePos: ctx.pos, pipeSize: ctx.size };
  const add = (f) => addAny({ names: [name], ...f, cmd });
  const tested = (cases, subject = p.name) => { if (cases && cases.length) add({ rule: "tested", subject, lies: false, cases }); };
  const file = redirectsToFile(c), piped = ctx.size > 1 && ctx.pos < ctx.size - 1;

  // "go test -v ./... | grep -- '--- PASS'" with pipefail is the tested check itself.
  const greps = piped && ctx.pipefail && nameOf(ctx.item.cmds[ctx.pos + 1]) === "grep";
  if (greps && (["go", "cargo"].includes(name) && a[0] === "test" || name === "node" && a[0] === "--test")) return;

  switch (name) {
    case "curl": {
      const fails = hasFlag(a, ["f"], ["--fail", "--fail-with-body"], CURL_VALUES);
      // -o /dev/null throws the body away, and -o - sends it to standard output: nothing is saved.
      const at = a.findIndex((x) => /^(-[a-zA-Z#]*o|--output)$/.test(x));
      const nowhere = (at >= 0 && /^(-|\/dev\/(null|stdout|stderr))$/.test(a[at + 1] || "")) || a.some((x) => /^(-[a-zA-Z#]*o|--output=)(-|\/dev\/(null|stdout|stderr))$/.test(x));
      const saves = file || (!nowhere && hasFlag(a, ["o", "O"], ["--output", "--remote-name", "--remote-name-all"], CURL_VALUES));
      const looks = a.some((x) => /%\{(http_code|response_code)\}/.test(x));      // prints the status: the user looks at it
      if (!fails && saves) add({
        rule: "curl-no-fail", subject: "curl", lies: true, likely: !looks,
        say: "Without -f (--fail), curl treats a server error page (404, 500) as a normal download and ends with 0.",
        check: "add -f (or --fail-with-body)",
        cases: hasFlag(a, ["O"], ["--remote-name"], CURL_VALUES) ? ["curl-remote-name--http-404", "curl-remote-name--http-403", "curl-o--http-500"] : ["curl-o--http-404", "curl-o--http-500", "curl-o--http-403"],
      });
      if (saves) add(WRONG_CONTENT("curl", ["curl-o--http-cut-no-length", "curl-o--http-login-page"]));
      if (fails && saves) add({ rule: "curl-fail", subject: "curl with -f", lies: false, by_cure: "add --fail (-f)", cases: ["curl-o--http-404", "curl-o--http-403", "curl-o--http-429", "curl-o--http-500"] });
      return tested(["curl-o--http-404", "curl-o--http-cut", "curl-o--disk-full-middle"].slice(saves ? 1 : 0));
    }
    case "wget":
      if (ctx.size === 1 && hasFlag(a, ["O"], ["--output-document"], "OPoUeiatTQw") && !a.some((x) => /^-[a-zA-Z]*O-$/.test(x)) && a[a.indexOf("-O") + 1] !== "-") add(WRONG_CONTENT("wget", ["wget-O--http-cut-no-length", "wget-O--http-login-page"]));
      return tested((ONE.wget || []).filter((id) => !/--http-(cut-no-length|login-page)$/.test(id)));
    case "find": {
      const k = a.indexOf("-exec");
      if (k < 0) return tested(a.some((x) => /^-(execdir|ok|okdir)$/.test(x)) ? ["find-exec-semicolon--step-fails"] : ONE.find);
      const end = a.findIndex((x, j) => j > k && (x === ";" || x === "+"));
      // -exec used as a test (after "!" or followed by -print) filters files; that is not this case
      const asTest = a[k - 1] === "!" || a[k - 1] === "-not" || a.slice(end + 1).some((x) => /^-(print|delete|ls|fprint|exec)/.test(x));
      if (end > 0 && a[end] === ";" && !asTest) {
        const plus = a[end - 1] === "{}" && a.slice(k, end).filter((x) => x.includes("{}")).length === 1;
        add({
          rule: "find-exec", subject: "find -exec ... \\;", lies: true, likely: true,
          say: "With -exec ... \\;, find ends with 0 even when the command fails for some files.",
          check: plus ? "end -exec with + instead of \\;" : "ending with + does not fit here, because that form works only when {} is the last word. For one file at a time, use a loop that ends with || exit 1",
          no_cure: !plus,
          cases: ["find-exec-semicolon--step-fails"],
        });
      } else if (a[end] === "+") add({ rule: "find-plus", subject: "find -exec ... +", lies: false, by_cure: "end -exec with + instead of \\;", cases: ["find-exec-semicolon--step-fails"] });
      return;
    }
    case "xargs": return tested(["xargs-gzip--step-fails"]);
    case "cat": if (piped) return; return tested(ONE.cat);
    case "make":
      if (a.some((x) => /pipefail/.test(x))) return;
      return add({
        rule: "make", subject: "make, when a recipe line has a pipe", lies: false, likely: false,
        say: "make stops at a failing recipe line, but a recipe line with a pipe hides failures before its last command.",
        check: "make SHELL=/bin/bash .SHELLFLAGS='-o pipefail -c'",
        cases: ["make-pipe--step-fails", "make-plain--step-fails"],
      });
    case "node":
      if (a.some((x) => /^--test(=|$)/.test(x))) return add({
        rule: "node-test", subject: "node --test", lies: true, likely: true,
        when_output: (o) => /^(#|\u2139) tests 0$/m.test(o),
        say: "node --test ends with 0 when it finds no test files.",
        check: "check that '# pass' shows at least 1",
        cases: ["node-test--tests-not-found"],
      });
      if (/^(-v|--version|-h|--help|--check|-c)$/.test(a[0] || "")) return tested(ONE.node);
      if (file) add({
        rule: "node-console", subject: "node", lies: true, likely: false,
        say: a[0] === "-p" || a[0] === "--print" ? "node -p ends with 0 when the result cannot be written." : "console.log ignores write errors: if the disk fills up, the output is lost and node still ends with 0.",
        check: "write with process.stdout.write, which fails loudly",
        cases: a[0] === "-p" || a[0] === "--print" ? ["node-p--dev-full", "node-p--disk-full-middle"] : ["node-console-log--dev-full", "node-console-log--disk-full-middle"],
      }); else tested(ONE.node);
      return;
    case "java":
      if (/^--?(version|help|showversion)$/.test(a[0] || "")) return tested(ONE.java);
      if (file) add({
        rule: "java-out", subject: "java", lies: true, likely: false,
        say: "System.out never reports write errors by itself: if the disk fills up, output is lost and java ends with 0.",
        check: "call System.out.checkError() at the end of the program",
        cases: ["java-printf--dev-full", "java-printf--disk-full-middle"],
      }); else tested(ONE.java);
      return;
    case "psql": {
      const script = hasFlag(a, ["f"], ["--file"], "hpUPudScfvLoFR") || c.redirects.some((r) => /^<{1,3}$/.test(r.op)) || (ctx.pos > 0 && !hasFlag(a, ["c"], ["--command"], "hpUPudScfvLoFR"));
      const stops = a.some((x) => /ON_ERROR_STOP=(1|on|true|yes)$/i.test(x));
      if (script && stops) return add({ rule: "psql-stop", subject: "psql with ON_ERROR_STOP", lies: false, by_cure: "add -v ON_ERROR_STOP=1", cases: ["psql-f--bad-statement", "psql-stdin--bad-statement"] });
      if (script) return add({
        rule: "psql-script", subject: "psql", lies: true, likely: true,
        when_output: (o) => /ERROR:/.test(o),
        say: "psql goes on after an error in a SQL file and still ends with 0, unless ON_ERROR_STOP is set.",
        check: "add -v ON_ERROR_STOP=1",
        cases: hasFlag(a, ["f"], ["--file"], "hpUPudScfvLoFR") ? ["psql-f--bad-statement"] : ["psql-stdin--bad-statement"],
      });
      return tested(ONE.psql);
    }
    case "mysql": case "mariadb":
      if (hasFlag(a, ["f"], ["--force"], "hpuPSDe") && !hasFlag(a, ["e"], ["--execute"], "hpuPSD")) return add({
        rule: "mysql-force", subject: "mysql --force", lies: true, likely: true,
        when_output: (o) => /ERROR \d+/.test(o),
        say: "With --force, mysql goes on after an SQL error and ends with 0.",
        check: "leave out --force",
        cases: ["mysql-force--bad-statement"],
      });
      return tested(name === "mysql" ? ONE.mysql : null);
    case "sqlite3":
      if (a.some((x) => /^\.dump/.test(x))) {
        const db = a.find((x) => !x.startsWith("-")) || "";
        const checked = /mode=r[wo]/.test(db);
        if (!file && checked) return;
        return add({
          rule: "sqlite3-dump", subject: "sqlite3 .dump", lies: true, likely: false,
          say: ((checked ? "" : "If the database file does not exist, sqlite3 creates a new empty one and says OK.") + (file ? " When the disk fills up while the dump is written, it says nothing and ends with 0." : "")).trim(),
          check: "test -f DB first, or open it as 'file:DB?mode=rw'",
          cases: [...(checked ? [] : ["sqlite3-dump--db-missing"]), ...(file ? ["sqlite3-dump--disk-full-middle"] : [])],
        });
      }
      return tested(ONE.sqlite3);
    case "go": {
      if (a[0] === "-C") a.splice(0, 2);
      if (a[0] === "test" && !a.includes("-c")) return add({
        rule: "go-test", subject: "go test", lies: true, likely: true,
        when_output: (o) => /\[no test files\]|\[no tests to run\]/.test(o) && !/^ok\s+\S+\s+([\d.]+s|\(cached\))\s*(coverage:.*)?$/m.test(o) && !/--- PASS/.test(o),
        say: "go test ends with 0 when it found no test files, or when -run matched no test.",
        check: "run with -v and check that at least one '--- PASS' line appears",
        cases: a.some((x) => /^--?run(=|$)/.test(x)) ? ["go-test-run--test-renamed"] : ["go-test--tests-not-found"],
      });
      if (a[0] === "run" && file) return add({
        rule: "go-print", subject: "go run", lies: true, likely: false,
        say: "fmt.Println and fmt.Printf return write errors that programs usually ignore: if the disk fills up, output is lost and the program ends with 0.",
        check: "check the error that fmt.Printf returns",
        cases: ["go-printf--dev-full", "go-printf--disk-full-middle"],
      });
      return tested(["go-test--tests-not-found"], "go " + (a[0] || ""));
    }
    case "cargo": {
      const rest = a.slice(1), cut = rest.indexOf("--");
      const head = cut < 0 ? rest : rest.slice(0, cut), tail = cut < 0 ? [] : rest.slice(cut + 1);
      const filter = head.some((x, j) => !x.startsWith("-") && !/^(-p|--package|--features|-F|--test|--bin|--example|--bench|--target|--manifest-path|--profile|-j|--jobs|--target-dir|--exclude|--color|--message-format|-Z)$/.test(head[j - 1] || ""))
        || tail.some((x, j) => !x.startsWith("-") && !/^--(test-threads|skip|color|format)$/.test(tail[j - 1] || ""));
      if (a[0] === "test" && filter) return add({
        rule: "cargo-test", subject: "cargo test NAME", lies: true, likely: true,
        when_output: (o) => /running 0 tests/.test(o) && !/running [1-9]\d* tests?/.test(o),
        say: "cargo test ends with 0 when its name filter matches no test.",
        check: "check that 'test result: ok.' shows at least 1 passed",
        cases: ["cargo-test-filter--test-renamed"],
      });
      return tested(["cargo-test-filter--test-renamed"], "cargo " + (a[0] || ""));
    }
    case "apt-get":
      if (a.includes("update")) {
        if (a.some((x) => /^--error-on|^-eany/.test(x))) return add({ rule: "apt-any", subject: "apt-get update --error-on=any", lies: false, by_cure: "add --error-on=any", cases: ["apt-get-update--http-500", "apt-get-update--mirror-down"] });
        return add({
          rule: "apt-update", subject: "apt-get update", lies: true, likely: true,
          when_output: (o) => /^W: (Failed to fetch|Some index files)|Could not connect|Temporary failure resolving/m.test(o),
          say: "apt-get update ends with 0 when a mirror is down or answers with a server error: it keeps the old package list.",
          check: "add --error-on=any",
          cases: ["apt-get-update--http-500", "apt-get-update--mirror-down"],
        });
      }
      return tested(ONE["apt-get"]);
    case "docker":
      if (hasFlag(a, [], ["--wait"])) return;           // the tested check is already there
      return tested(ONE.docker);
    case "local":
      if (c.subs.length && a.some((x) => /^[A-Za-z_][A-Za-z0-9_]*=.*\$\(/.test(x)) && [...simples(tree(c.subs[0]))].some(canFail)) add({
        rule: "local-subst", subject: "local x=$( )", lies: true, likely: false, whole: true,
        say: "local x=$(cmd) ends with the exit code of local, so a failure of cmd is hidden.",
        check: "declare first, then assign on its own line",
        cases: ["local-assignment--step-fails"],
      });
      return;
    case "export": case "declare": case "typeset": case "readonly":
      if (c.subs.length && a.some((x) => /^[A-Za-z_][A-Za-z0-9_]*=.*\$\(/.test(x)) && [...simples(tree(c.subs[0]))].some(canFail))
        note(`${p.name} x=$(cmd) gives back the exit code of ${p.name}, not of cmd. We tested this only with local.`);
      return;
    default:
      if (runsOwnProgram(name, a) && !(file && LYING_RUNNERS.has(name) && /\.\w+$/.test(a.find((x) => !x.startsWith("-")) || ""))) return tested(ONE[name]);
      if (LYING_RUNNERS.has(name) && runsOwnProgram(name, a)) return add({
        rule: "own-program", subject: p.name, lies: true, likely: false,
        say: `The usual way to print in ${name} programs ignores write errors: if the disk fills up, output is lost and it still ends with 0.`,
        check: "set -o pipefail, and pipe through cat, which reports write errors",
        cases: (ONE[name] || []).filter((id) => /--(dev-full|disk-full-middle)$/.test(id)),
      });
      return tested(ONE[name]);
  }
}
const LYING_RUNNERS = new Set(["lua", "Rscript", "bun"]);

// A download is only as good as what the server sent. No option of curl or wget can see these.
const WRONG_CONTENT = (name, cases) => ({
  rule: "wrong-content", subject: name + " (what the server sends)", names: [], lies: true, likely: false,
  say: "If the connection drops and the server gave no length, or if it sends a sign-in page with 200, the download looks fine to any client.",
  check: "compare a checksum that the publisher gives",
  cases,
});

// Programs tested on their own (made from the data, see tools/build_lookup.py), by one name each.
const ONE = {};
for (const [name, ids] of Object.entries(PROGRAMS)) {
  const n = canonical(name);
  ONE[n] = [...new Set([...(ONE[n] || []), ...ids])];
}

/** Every case id the rules can name, so a test can check that each is in the data. */
export const ALL_CASE_IDS = (source) => [...new Set([...Object.values(ONE).flat(), ...Object.values(PIPE_CASES).flat(),
  ...[...source.matchAll(/"([\w.-]+--[a-z0-9-]+)"/g)].map((m) => m[1])])];
