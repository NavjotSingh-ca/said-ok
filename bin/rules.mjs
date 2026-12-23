// Rules that connect a command line to tested cases. A rule never states a
// result itself: it names case ids, and every number comes from data/commands.json.
//
// `likely: true` marks faults that happen in ordinary work (a server error, a
// failing step in a pipe or loop). Only those make the Claude Code hook speak.

import { parse, program, hasFlag, shellOptions, innerScript } from "./shell.mjs";
import { PROGRAMS } from "./programs.generated.mjs";

const FAIL_FLAGS = { short: ["f"], long: ["--fail", "--fail-with-body", "--fail-early"] };

// Programs that accept empty input happily, so a failure before them in a pipe is hidden.
const QUIET_SINKS = new Set(["gzip", "pigz", "xz", "bzip2", "zstd", "sort", "uniq", "tee", "cat", "sh", "bash", "dash",
  "head", "tail", "wc", "tr", "sed", "awk", "gawk", "cut", "base64", "psql", "mysql", "sqlite3", "redis-cli", "jq"]);

// Shell words and commands that do not fail in ordinary use, so they hide nothing.
const CANT_FAIL = new Set(["echo", "printf", ":", "true", "yes", "seq", "sleep", "break", "continue", "read", "getopts",
  "shift", "local", "export", "cd", "set", "test", "[", "[[", "case", "esac", "select", "if", "elif", "then", "fi",
  "else", "do", "done", "while", "until", "for", "return", "exit", "unset", "declare", "typeset", "readonly", "wait", "trap", "source", "."]);

function redirectsToFile(c) {
  return c.redirects.some((r) => (r.op === ">" || r.op === ">>" || r.op === ">|" || r.op === "&>") && r.target && !/^\/dev\/(null|stderr|stdout|tty)$/.test(r.target) && (r.fd === "" || r.fd === "1"));
}

// The part of a command that makes it a different job: "openssl dgst" and "openssl version",
// "unzip -p" and "unzip", "tar -c" and "tar -x". A result for one says nothing about the other.
const SUBCOMMANDS = new Set(["openssl", "systemctl", "git", "npm", "pnpm", "yarn", "pip", "pip3", "cargo", "go", "uv", "7z", "apt", "apt-get"]);

function modeOf(name, args) {
  if (name === "docker") {
    // "docker run -d" and "docker run" are different jobs (the second waits for the program),
    // and so are "docker compose up -d", "docker compose up" and "docker build".
    const words = args.filter((x) => !x.startsWith("-"));
    const detached = args.some((x) => x === "-d" || x === "--detach" || /^-[a-zA-Z]*d[a-zA-Z]*$/.test(x));
    const sub = words[0] || "";
    if (sub === "compose") return "compose " + (words.find((w) => ["up", "down", "build", "run", "start", "pull"].includes(w)) || "") + (detached ? " -d" : "");
    if (sub === "run" || (sub === "container" && words[1] === "run")) return "run" + (detached ? " -d" : "");
    return sub;
  }
  if (SUBCOMMANDS.has(name)) {
    for (let i = 0; i < args.length; i++) {
      if (name === "git" && (args[i] === "-C" || args[i] === "-c")) { i++; continue; }
      if (!args[i].startsWith("-")) return args[i];
    }
    return "";
  }
  if (name === "nginx") return args.includes("-s") ? "-s " + (args[args.indexOf("-s") + 1] || "") : (args.includes("-t") ? "-t" : "");
  if (name === "sqlite3") return args.some((x) => /^\.dump/.test(x)) ? "dump" : "";
  if (name === "unzip") return hasFlag(args, ["p"], []) ? "p" : "";
  if (name === "tar") {
    const first = args[0] || "";
    const letters = args.filter((x) => /^-[A-Za-z]/.test(x)).join("") + (/^[a-zA-Z]+$/.test(first) ? first : "") + args.filter((x) => x.startsWith("--")).map((x) => ({ "--create": "c", "--extract": "x", "--get": "x", "--list": "t" })[x] || "").join("");
    return ["c", "x", "t"].find((m) => letters.includes(m)) || "";
  }
  return null;
}

const OUTPUT_FAULTS = new Set(["dev-full", "disk-full", "disk-full-middle", "file-size-limit", "read-only-dir"]);

/** Was this case tested in the same form as command c? If not, its result must not be shown for c. */
export function sameForm(c, entry) {
  const tested = parse(entry.command || "");
  const mine = program(c.argv);
  const same = tested.filter((t) => program(t.argv).name.replace(/[\d.]+$/, "") === mine.name.replace(/[\d.]+$/, ""));
  const t = same[0] || tested[tested.length - 1];
  if (!t) return true;
  if (tested.length > 1 && t.pipeSize > 1 && c.pipeSize < 2) return false;
  // Tested while writing its output into a file: that says nothing when the output goes to the screen or a pipe.
  if (OUTPUT_FAULTS.has(entry.fault) && redirectsToFile(t) && !redirectsToFile(c)) return false;
  const mode = modeOf(mine.name, mine.args);
  return mode === null || !same.length || mode === modeOf(mine.name, program(t.argv).args);
}

export function findings(line) {
  const out = [];
  const seen = new Set();
  const add = (f) => { const k = f.rule + ":" + (f.subject || ""); if (!seen.has(k)) { seen.add(k); out.push(f); } };
  walk(line, add, 0);
  return out;
}

function walk(line, add, depth) {
  const cmds = parse(line);
  const progs = cmds.map((c) => program(c.argv));
  // bash -c '...' and sh -c '...': look inside too
  cmds.forEach((c) => {
    const inner = innerScript(c.argv);
    if (inner && depth < 3) walk(inner.script, add, depth + 1);
  });

  // ---- pipes
  const pipes = {};
  cmds.forEach((c, i) => { if (c.pipeSize > 1) (pipes[c.pipe] = pipes[c.pipe] || []).push(i); });
  for (const idx of Object.values(pipes)) {
    const first = idx[0], last = idx[idx.length - 1];
    const opts = shellOptions(cmds, first);
    if (opts.pipefail) continue;
    const names = idx.map((i) => progs[i].name);
    const lastName = names[names.length - 1];
    const firstName = names[0];
    const sinkWrites = redirectsToFile(cmds[last]) || ["tee", "sh", "bash"].includes(lastName);
    const canFail = names.slice(0, -1).some((n) => n && !CANT_FAIL.has(n));
    if (!canFail) continue;
    let ids = ["pipe-cat-gzip--step-fails", "pipe-cat-sort--step-fails", "pipe-tee--step-fails", "zcat-pipe-sort--input-cut"];
    if (firstName === "curl" && ["sh", "bash"].includes(lastName)) ids = ["curl-fsSL-pipe-bash--http-404", "curl-sSL-pipe-sh--http-404"];
    if (firstName === "pg_dump") ids = ["pg_dump-pipe-gzip--step-fails"].concat(ids);
    if (firstName === "mysqldump") ids = ["mysqldump-pipe-gzip--step-fails"].concat(ids);
    if (opts.errexit) ids = ["set-e-pipe--step-fails"].concat(ids);
    add({
      rule: "pipe", subject: names.join(" | "), lies: true,
      likely: sinkWrites && QUIET_SINKS.has(lastName),
      say: `In a pipe, only the last command's exit code counts. If ${names.slice(0, -1).join(" or ")} fails, the line can still end with 0.` +
        (opts.errexit ? " set -e does not change this." : ""),
      check: "set -o pipefail (before the pipe)",
      cases: ids,
    });
  }

  // ---- loops
  cmds.forEach((c, i) => {
    if (c.argv[0] === "for" || c.argv[0] === "while" || c.argv[0] === "until") {
      const opts = shellOptions(cmds, i);
      const body = cmds.slice(i + 1).filter((b) => b.loop && !b.header);
      if (body.some((b) => b.argv[0] === "case") || /\bcoproc\b/.test(line)) return;
      const guarded = body.some((b) => b.joinBefore === "||") || opts.errexit;
      const real = body.filter((b) => { const n = program(b.argv).name; return n && !CANT_FAIL.has(n); });
      if (!guarded && real.length) {
        add({
          rule: "loop", subject: c.argv[0] + " loop", lies: true, likely: true,
          say: `A ${c.argv[0]} loop ends with the exit code of its last command. A failure in an earlier round is lost.`,
          check: `add || exit 1 after the command inside the loop, or set -e before it`,
          cases: c.argv[0] === "for" ? ["for-loop-gzip--step-fails"] : ["while-read-gzip--step-fails"],
        });
      }
    }
  });

  // ---- `a; b`: the status is b's
  cmds.forEach((c, i) => {
    const closing = ["done", "do", "then", "fi", "esac", "else", "}"].includes(c.argv[0]);
    if (i > 0 && c.joinBefore === ";" && !c.loop && !closing && !cmds[i - 1].loop && cmds[i - 1].argv[0] !== "done") {
      const prev = progs[i - 1].name, now = progs[i].name;
      if (!prev || CANT_FAIL.has(prev) || CANT_FAIL.has(cmds[i - 1].argv[0]) || ["if", "elif", "while", "until"].includes(cmds[i - 1].argv[0])) return;
      if (redirectsToFile(c)) return;
      if (i !== cmds.length - 1 && ["echo", "printf"].includes(now)) return;   // only a final "echo done" reports the status
      if (/^[A-Za-z_][A-Za-z0-9_]*=\$\(/.test(cmds[i - 1].argv[0] || "") && !progs[i - 1].name) return;
      add({
        rule: "semicolon", subject: `${prev}; ${now}`, lies: true,
        likely: ["echo", "printf", "true", ":"].includes(now),
        say: `With ';' the line ends with the exit code of ${now}. If ${prev} failed, that is lost.`,
        check: "use && instead of ;",
        cases: ["semicolon-then-echo--step-fails"],
      });
    }
  });

  // ---- x=$(cmd) followed by a use of x
  cmds.forEach((c, i) => {
    const a = c.argv[0] || "";
    if (c.argv.length === 1 && /^[A-Za-z_][A-Za-z0-9_]*=\$\(/.test(a) && cmds[i + 1] && cmds[i + 1].joinBefore === ";") {
      add({
        rule: "subst", subject: a.split("=")[0] + "=$( )", lies: true, likely: true,
        say: "If the command inside $( ) fails, the variable is just empty and the next command runs anyway.",
        check: "put && after the assignment",
        cases: ["command-substitution--step-fails"],
      });
    }
  });

  // ---- `a & wait`: wait without a job number always ends with 0
  cmds.forEach((c, i) => {
    if (c.argv[0] !== "wait" || c.argv.length > 1) return;
    const started = cmds.slice(0, i).map((x, k) => ({ name: progs[k].name, bg: cmds[k + 1] && cmds[k + 1].joinBefore === "&" })).filter((x) => x.bg && x.name && !CANT_FAIL.has(x.name));
    if (started.length) add({
      rule: "wait", subject: `${started.map((x) => x.name).join(", ")} & wait`, lies: true, likely: false,
      say: "wait without a process id always ends with 0, also when the background job failed.",
      check: "wait for each job by its process id: wait $!",
      cases: ["background-wait--step-fails"],
    });
  });

  // ---- local x=$(cmd): the status is local's, not cmd's
  cmds.forEach((c) => {
    if (["local", "declare", "typeset", "export", "readonly"].includes(c.argv[0]) && c.argv.some((x) => /^[A-Za-z_][A-Za-z0-9_]*=.*\$\(/.test(x))) add({
      rule: "local-subst", subject: `${c.argv[0]} x=$( )`, lies: true, likely: false,
      say: `${c.argv[0]} x=$(cmd) ends with the exit code of ${c.argv[0]}, so a failure of cmd is hidden.`,
      check: "declare first, then assign on its own line",
      cases: ["local-assignment--step-fails"],
    });
  });

  // ---- single programs
  const addAny = add;
  cmds.forEach((c, i) => {
    const p = progs[i];
    const a = p.args;
    const add = (f) => addAny({ ...f, cmd: c });
    switch (p.name) {
      case "curl": {
        const fails = hasFlag(a, FAIL_FLAGS.short, FAIL_FLAGS.long);
        const saves = hasFlag(a, ["o", "O"], ["--output", "--remote-name", "--remote-name-all"]) || redirectsToFile(c);
        if (!fails && (saves || c.pipeSize > 1)) {
          add({
            rule: "curl-no-fail", subject: "curl", lies: true, likely: saves,
            say: "Without -f (--fail), curl treats a server error page (404, 500) as a normal download and ends with 0.",
            check: "add -f (or --fail-with-body)",
            cases: ["curl-o--http-404", "curl-o--http-500", "curl-remote-name--http-404"],
          });
        }
        add({ rule: "tested", subject: "curl", lies: false, cases: ["curl-o--http-cut", "curl-o--disk-full-middle"] });
        add(NO_LENGTH("curl", ["curl-o--http-cut-no-length"]));
        break;
      }
      case "wget":
        add({ rule: "tested", subject: "wget", lies: false, cases: ["wget-O--http-404", "wget-O--http-cut", "wget-qO-pipe-tar--http-404"] });
        add(NO_LENGTH("wget", ["wget-O--http-cut-no-length"]));
        break;
      case "find":
        if (a.includes("-exec") || a.includes("-execdir") || a.includes("-ok")) {
          const k = a.findIndex((x) => x === "-exec" || x === "-execdir");
          const tail = a.slice(k);
          const semicolon = tail.includes(";") || tail.includes("\\;");
          // -exec used as a test (after "!" or followed by -print) filters files; that is not this case
          const asTest = a[k - 1] === "!" || a[k - 1] === "-not" || tail.slice(tail.findIndex((x) => x === ";" || x === "\\;") + 1).some((x) => /^-(print|delete|ls|fprint)/.test(x));
          if (semicolon && !tail.includes("+") && !asTest) {
            add({
              rule: "find-exec", subject: "find -exec ... \\;", lies: true, likely: true,
              say: "With -exec ... \\;, find ends with 0 even when the command fails for some files.",
              check: "end -exec with + instead of \\;",
              cases: ["find-exec-semicolon--step-fails"],
            });
          }
        }
        break;
      case "xargs":
        add({ rule: "tested", subject: "xargs", lies: false, cases: ["xargs-gzip--step-fails"] });
        break;
      case "parallel":
        add({ rule: "tested", subject: "parallel", lies: false, cases: ["parallel-gzip--step-fails", "parallel-k--dev-full", "parallel-k--disk-full-middle"] });
        break;
      case "make":
        add({
          rule: "make", subject: "make", lies: false, likely: false,
          say: "make itself stops at a failing recipe line, but a recipe line with a pipe hides failures before its last command.",
          check: "make SHELL=/bin/bash .SHELLFLAGS='-o pipefail -c'",
          cases: ["make-plain--step-fails", "make-pipe--step-fails"],
        });
        break;
      case "node":
      case "nodejs":
        if (a.includes("--test")) {
          add({
            rule: "node-test", subject: "node --test", lies: true, likely: true,
            when_output: (out) => /^# tests 0$/m.test(out),
            say: "node --test ends with 0 when it finds no test files.",
            check: "check that '# pass' shows at least 1",
            cases: ["node-test--tests-not-found"],
          });
          break;
        }
        if (redirectsToFile(c) || c.pipeSize > 1) {
          add({
            rule: "node-console", subject: "node", lies: true, likely: false,
            say: "console.log ignores write errors: if the disk fills up, the output is lost and node still ends with 0.",
            check: "write with process.stdout.write, which fails loudly",
            cases: ["node-console-log--dev-full", "node-console-log--disk-full-middle"],
          });
        }
        add({ rule: "tested", subject: "node", lies: false, cases: ["node-writefilesync--disk-full-middle", "node-createwritestream--disk-full-middle", "node-console-log--read-only-dir"] });
        break;
      case "java":
        if (redirectsToFile(c) || c.pipeSize > 1) {
          add({
            rule: "java-out", subject: "java", lies: true, likely: false,
            say: "System.out never reports write errors by itself: if the disk fills up, output is lost and java ends with 0.",
            check: "call System.out.checkError() at the end of the program",
            cases: ["java-printf--dev-full", "java-printf--disk-full-middle"],
          });
        }
        break;
      case "psql": {
        const script = hasFlag(a, ["f"], ["--file"]) || c.redirects.some((r) => r.op === "<");
        const stops = a.some((x) => /ON_ERROR_STOP=(1|on|true)/i.test(x));
        if (script && !stops) {
          add({
            rule: "psql-script", subject: "psql", lies: true, likely: true,
            when_output: (out) => /ERROR:/.test(out),
            say: "psql goes on after an error in a SQL file and still ends with 0, unless ON_ERROR_STOP is set.",
            check: "add -v ON_ERROR_STOP=1",
            cases: ["psql-f--bad-statement", "psql-stdin--bad-statement"],
          });
        }
        break;
      }
      case "mysql":
      case "mariadb":
        if (a.includes("--force") || a.includes("-f")) {
          add({
            rule: "mysql-force", subject: "mysql --force", lies: true, likely: true,
            when_output: (out) => /ERROR \d+/.test(out),
            say: "With --force, mysql goes on after an SQL error and ends with 0.",
            check: "leave out --force",
            cases: ["mysql-force--bad-statement"],
          });
        } else add({ rule: "tested", subject: "mysql", lies: false, cases: ["mysql--bad-statement"] });
        break;
      case "sqlite3":
        if (!redirectsToFile(c) && !c.redirects.some((r) => r.op === "<") && !a.some((x) => /^\.dump/.test(x))) {
          add({ rule: "tested", subject: "sqlite3", lies: false, cases: SIMPLE.sqlite3 || [] });
          break;
        }
        add({
          rule: "sqlite3", subject: "sqlite3", lies: true, likely: false,
          say: "If the database file does not exist, sqlite3 creates a new empty one and says OK. And when the disk fills while writing a dump, it says nothing and ends with 0.",
          check: "test -f DB first, or open it as 'file:DB?mode=rw'",
          cases: ["sqlite3-dump--db-missing", "sqlite3-dump--disk-full-middle", "sqlite3-stdin--bad-statement"],
        });
        break;
      case "go":
        if (a[0] === "test") {
          add({
            rule: "go-test", subject: "go test", lies: true, likely: true,
            when_output: (out) => /\[no test files\]|\[no tests to run\]/.test(out) && !/^ok\s+\S+\s+[\d.]+s\s*$/m.test(out) && !/--- PASS/.test(out),
            say: "go test ends with 0 when it found no test files, or when -run matched no test.",
            check: "run with -v and check that at least one '--- PASS' line appears",
            cases: ["go-test--tests-not-found", "go-test-run--test-renamed"],
          });
        }
        if (a[0] === "run" && (redirectsToFile(c) || c.pipeSize > 1)) {
          add({
            rule: "go-print", subject: "go run", lies: true, likely: false,
            say: "fmt.Println and fmt.Printf return write errors that programs usually ignore: if the disk fills up, output is lost and the program ends with 0.",
            check: "check the error that fmt.Printf returns",
            cases: ["go-printf--dev-full", "go-printf--disk-full-middle"],
          });
        }
        break;
      case "cargo":
        if (a[0] === "test") {
          add({
            rule: "cargo-test", subject: "cargo test", lies: true, likely: true,
            when_output: (out) => /running 0 tests/.test(out) && !/running [1-9]\d* tests?/.test(out),
            say: "cargo test ends with 0 when its name filter matches no test.",
            check: "check that 'test result: ok.' shows at least 1 passed",
            cases: ["cargo-test-filter--test-renamed"],
          });
        }
        break;
      case "apt-get":
      case "apt":
        if (a.includes("update") && !a.some((x) => x.startsWith("--error-on") || x === "-eany")) {
          add({
            rule: "apt-update", subject: "apt-get update", lies: true, likely: true,
            when_output: (out) => /^W: (Failed to fetch|Some index files)|Could not connect|Temporary failure resolving/m.test(out),
            say: "apt-get update ends with 0 when a mirror is down or answers with a server error: it keeps the old package list.",
            check: "add --error-on=any",
            cases: ["apt-get-update--http-500", "apt-get-update--mirror-down", "apt-get-update--http-404"],
          });
        }
        break;
      case "pg_dump":
        add({ rule: "tested", subject: "pg_dump", lies: false, cases: ["pg_dump--disk-full-middle", "pg_dump-f--disk-full-middle"] });
        break;
      case "mysqldump":
        add({ rule: "tested", subject: "mysqldump", lies: false, cases: ["mysqldump--disk-full-middle"] });
        break;
      case "pip":
      case "pip3":
        add({ rule: "tested", subject: "pip install", lies: false, cases: ["pip-install--http-404", "pip-install--http-500", "pip-install--http-cut"] });
        break;
      case "npm":
        if (a[0] === "install" || a[0] === "i") add({ rule: "tested", subject: "npm install", lies: false, cases: ["npm-install--http-404", "npm-install--http-500", "npm-install--http-cut"] });
        break;
      case "pytest":
        add({ rule: "tested", subject: "pytest", lies: false, cases: ["pytest--tests-not-found"] });
        break;
      case "jest":
        add({ rule: "tested", subject: "jest", lies: false, cases: ["jest--tests-not-found"] });
        break;
      case "vitest":
        add({ rule: "tested", subject: "vitest", lies: false, cases: ["vitest-run--tests-not-found"] });
        break;
      case "mocha":
        add({ rule: "tested", subject: "mocha", lies: false, cases: ["mocha--tests-not-found"] });
        break;
      default: {
        const simple = SIMPLE[p.name];
        if (simple) add({ rule: "tested", subject: p.name, lies: false, cases: simple });
      }
    }
  });
}

// A download whose server sends no length: when the connection drops, the client cannot know.
const NO_LENGTH = (name, cases) => ({
  rule: "no-length", subject: name + " (server sends no length)", lies: true, likely: false,
  say: "If the server sends no length and the connection drops, the download looks complete to any client. This is how HTTP works, not a bug in " + name + ".",
  check: "no short check works on the client; compare a size or checksum the publisher gives",
  cases,
});

// Programs tested on their own, where the result is in the data. The lookup
// reports what the data says about them, honest or not.
const SIMPLE = {
  gzip: ["gzip-c--dev-full", "gzip-c--disk-full-middle", "gzip-c--read-only-dir"],
  gunzip: ["gunzip-c--dev-full", "gunzip-c--disk-full-middle", "gunzip-c--input-cut", "gunzip-c--input-byte-changed"],
  zcat: ["zcat-pipe-sort--input-cut", "zcat-pipe-sort--input-byte-changed"],
  tar: ["tar-czf--disk-full-middle", "tar-xzf--disk-full-middle", "tar-xzf--input-cut", "tar-xzf--input-byte-changed"],
  cp: ["cp--disk-full-middle", "cp-r--disk-full-middle", "cp--read-only-dir"],
  rsync: ["rsync-a--disk-full-middle"],
  sort: ["sort-o--disk-full-middle", "sort-o--read-only-dir"],
  jq: ["jq--dev-full", "jq--input-cut", "jq--input-byte-changed"],
  python3: ["python3-print--dev-full", "python3-print--disk-full-middle", "python3-write-no-close--disk-full-middle", "python3-write-with--disk-full-middle", "python3-json-tool--dev-full"],
  python: ["python3-print--dev-full", "python3-print--disk-full-middle"],
  printf: ["bash-printf--dev-full"],
  cat: ["cat--dev-full", "cat--disk-full-middle"],
  sed: ["sed--dev-full", "sed--disk-full-middle"],
  awk: ["awk--dev-full", "awk--disk-full-middle"],
  gawk: ["awk--dev-full", "awk--disk-full-middle"],
  grep: ["grep--dev-full", "grep--disk-full-middle"],
  cut: ["cut--dev-full", "cut--disk-full-middle"],
  tr: ["tr--dev-full", "tr--disk-full-middle"],
  head: ["head--dev-full", "head--disk-full-middle"],
  tail: ["tail--dev-full", "tail--disk-full-middle"],
  uniq: ["uniq--dev-full", "uniq--disk-full-middle"],
  base64: ["base64--dev-full", "base64--disk-full-middle"],
  tee: ["tee--dev-full", "tee--disk-full-middle"],
  iconv: ["iconv--dev-full", "iconv--disk-full-middle"],
  paste: ["paste--dev-full", "paste--disk-full-middle"],
  dd: ["dd--dev-full", "dd--disk-full-middle"],
  xxd: ["xxd--dev-full", "xxd--disk-full-middle"],
  perl: ["perl-pe--dev-full", "perl-pe--disk-full-middle", "perl-printf--dev-full", "perl-printf--disk-full-middle"],
  ruby: ["ruby-puts--dev-full", "ruby-puts--disk-full-middle"],
  php: ["php-echo--dev-full", "php-echo--disk-full-middle"],
  xz: ["xz-c--dev-full", "xz-c--disk-full-middle"],
  bzip2: ["bzip2-c--dev-full", "bzip2-c--disk-full-middle"],
  pigz: ["pigz-c--dev-full", "pigz-c--disk-full-middle"],
  unzip: ["unzip--disk-full-middle", "unzip--input-cut", "unzip--input-byte-changed"],
  factor: ["factor--dev-full", "factor--disk-full-middle"],
  zip: ["zip-r--disk-full-middle"],
  "7z": ["7z-x--disk-full-middle"],
  aria2c: ["aria2c--http-404", "aria2c--http-cut"],
  git: ["git-clone-local--disk-full-middle"],
};

// Add every program the data has tested on its own (made from the data, see tools/build_lookup.py).
for (const [name, ids] of Object.entries(PROGRAMS)) {
  SIMPLE[name] = [...new Set([...(SIMPLE[name] || []), ...ids])];
}

export const ALL_CASE_IDS = () => {
  const ids = new Set(Object.values(SIMPLE).flat());
  // the ids named inside walk(); kept here so a test can check that each exists in the data
  for (const id of ["pipe-cat-gzip--step-fails", "pipe-cat-sort--step-fails", "pipe-tee--step-fails", "zcat-pipe-sort--input-cut",
    "curl-fsSL-pipe-bash--http-404", "curl-sSL-pipe-sh--http-404", "set-e-pipe--step-fails", "for-loop-gzip--step-fails",
    "while-read-gzip--step-fails", "semicolon-then-echo--step-fails", "command-substitution--step-fails", "curl-o--http-404",
    "curl-o--http-500", "curl-remote-name--http-404", "curl-o--http-cut", "curl-o--disk-full-middle", "curl-o--http-cut-no-length",
    "wget-O--http-404", "wget-O--http-cut", "wget-O--http-cut-no-length", "wget-qO-pipe-tar--http-404",
    "find-exec-semicolon--step-fails", "xargs-gzip--step-fails", "parallel-gzip--step-fails", "make-plain--step-fails",
    "make-pipe--step-fails", "node-console-log--dev-full", "node-console-log--disk-full-middle", "node-writefilesync--disk-full-middle",
    "node-createwritestream--disk-full-middle", "node-console-log--read-only-dir", "java-printf--dev-full", "java-printf--disk-full-middle",
    "go-printf--dev-full", "go-printf--disk-full-middle", "psql-f--bad-statement", "psql-stdin--bad-statement",
    "mysql-force--bad-statement", "mysql--bad-statement", "sqlite3-dump--db-missing", "sqlite3-dump--disk-full-middle",
    "sqlite3-stdin--bad-statement", "go-test--tests-not-found", "go-test-run--test-renamed", "cargo-test-filter--test-renamed",
    "apt-get-update--http-500", "apt-get-update--mirror-down", "apt-get-update--http-404", "pg_dump--disk-full-middle",
    "pg_dump-f--disk-full-middle", "mysqldump--disk-full-middle", "pip-install--http-404", "pip-install--http-500",
    "pip-install--http-cut", "npm-install--http-404", "npm-install--http-500", "npm-install--http-cut", "pytest--tests-not-found",
    "jest--tests-not-found", "vitest-run--tests-not-found", "mocha--tests-not-found", "node-test--tests-not-found",
    "pg_dump-pipe-gzip--step-fails", "mysqldump-pipe-gzip--step-fails",
    "background-wait--step-fails", "local-assignment--step-fails", "parallel-k--dev-full", "parallel-k--disk-full-middle"]) ids.add(id);
  return [...ids];
};
