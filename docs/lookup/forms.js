// Copy of bin/forms.mjs, made by tools/build_site.py.
// When is a command the same form as one that was tested? A result for "gzip -c data.txt > out"
// says nothing about "gzip data.txt", so a result is shown only when the program, its mode
// (openssl dgst, tar -x), its options and the way its output goes are the same. Options that do
// not change the job (-v, -q, a host name, a compression level) may differ.

import { parse, program, canonical } from "./shell.js";

export const CURL_VALUES = "AbBcCdDeEFhHKmoPQrtTuUwxXyYz";
const levels = ["-1", "-2", "-3", "-4", "-5", "-6", "-7", "-8", "-9"];
const PACK = { v: "S", free: ["-v", "-q", "--verbose", "--quiet", ...levels], same: { "--stdout": "-c", "--to-stdout": "-c", "--decompress": "-d", "--uncompress": "-d" } };
const DB = { v: "hpUPudSs", lv: ["--host", "--port", "--username", "--user", "--dbname", "--socket", "--defaults-file", "--defaults-extra-file", "--protocol"],
  free: ["-h", "-p", "-U", "-P", "-u", "-d", "-w", "-W", "-S", "--host", "--port", "--username", "--user", "--password", "--dbname", "--no-password", "--socket", "--defaults-file", "--defaults-extra-file", "--protocol"] };

// v: letters that take a value; lv: long options that take the next word as value; long: options have one
// dash and a whole word (find -type); free: options that do not change the job; same: two spellings.
const OPT = {
  gzip: PACK, gunzip: PACK, zcat: PACK, bzip2: PACK, bzcat: PACK, zstd: { ...PACK, v: "T" }, lz4: PACK,
  xz: { ...PACK, v: "T", free: [...PACK.free, "-T", "--threads"] }, xzcat: PACK, pigz: { ...PACK, v: "p", free: [...PACK.free, "-p"] },
  curl: { v: CURL_VALUES, lv: ["--output", "--header", "--user-agent", "--max-time", "--connect-timeout", "--retry", "--user", "--proxy"],
    free: ["-s", "-S", "-L", "-#", "-v", "-f", "--silent", "--show-error", "--location", "--fail", "--fail-with-body", "--progress-bar", "--verbose"], same: { "--output": "-o", "--remote-name": "-O" } },
  wget: { v: "OPoUeiatTQw", lv: ["--output-document"], free: ["-q", "-v", "-nv", "--quiet", "--no-verbose", "--show-progress", "--progress"], same: { "--output-document": "-O" } },
  aria2c: { v: "odxsjk", free: ["-q", "--quiet"], same: { "--out": "-o" } },
  tar: { v: "fCTXb", lv: ["--file", "--directory"], bundle: true, free: ["-f", "-C", "-v", "--file", "--directory", "--verbose"],
    same: { "--create": "-c", "--extract": "-x", "--get": "-x", "--list": "-t", "--gzip": "-z", "--bzip2": "-j", "--xz": "-J" } },
  zip: { free: ["-q", "-v", ...levels] }, unzip: { v: "dxP", free: ["-q", "-d"] }, "7z": { free: ["-y", "-bd"], attached: true },
  cp: { free: ["-v", "--verbose"], same: { "-R": "-r", "--recursive": "-r" } }, mv: { free: ["-v", "-f", "--verbose", "--force"] }, rm: { free: ["-v"], same: { "-R": "-r", "--recursive": "-r", "--force": "-f" } },
  mkdir: { v: "m", free: ["-v"], same: { "--parents": "-p" } }, ln: { free: ["-v"], same: { "--symbolic": "-s" } }, touch: {}, install: { v: "mogt", free: ["-v", "-m", "-o", "-g"] },
  rsync: { v: "efB", free: ["-v", "-h", "-P", "-q", "--progress", "--stats", "--info", "--verbose", "--human-readable"], same: { "--archive": "-a" } },
  scp: { v: "cDFiJloPSX", free: ["-q", "-P", "-i", "-o", "-v", "-C", "-4", "-6", "-F", "-J"] },
  split: { v: "abln", free: ["-a"] },
  grep: { v: "efmABCD", free: ["--color", "--colour", "-e"], same: { "--count": "-c", "--files-with-matches": "-l", "--line-number": "-n", "--only-matching": "-o", "--invert-match": "-v", "--extended-regexp": "-E" } },
  rg: { v: "efgmtTABC", free: ["--color", "--no-filename", "-I"] },
  sed: { v: "efl", attachedOnly: "i", free: ["-e", "--expression"], same: { "--in-place": "-i", "--quiet": "-n", "--silent": "-n", "-r": "-E", "--regexp-extended": "-E" } },
  awk: { v: "Fvf", free: ["-F", "-v"] }, gawk: { v: "Fvf", free: ["-F", "-v"] }, mawk: { v: "Fvf", free: ["-F", "-v"] },
  sort: { v: "ktToS", free: ["-T", "-S", "--parallel"], same: { "--output": "-o", "--unique": "-u", "--numeric-sort": "-n", "--reverse": "-r", "--version-sort": "-V" } },
  cut: { v: "dfcb", free: ["-d"] }, head: { v: "nc", same: { "--lines": "-n", "--bytes": "-c" }, number: "-n" }, tail: { v: "nc", same: { "--lines": "-n", "--bytes": "-c" }, number: "-n" },
  base64: { v: "w", same: { "--decode": "-d", "--wrap": "-w" } }, base32: { v: "w" }, xxd: { v: "slcog" }, od: { v: "AtNjw" }, fold: { v: "w" }, fmt: { v: "w" }, nl: { v: "bnsvw" }, strings: { v: "n" },
  column: { v: "sc" }, paste: { v: "d", free: ["-d"] }, join: { v: "t12oae" }, iconv: { v: "fto", free: ["--from-code", "--to-code"] }, csvcut: { v: "cd" }, uniq: { v: "fsw" },
  jq: { free: ["-M", "--monochrome-output"], same: { "--raw-output": "-r", "--compact-output": "-c", "--slurp": "-s" } }, yq: { same: { "--raw-output": "-r" } },
  find: { long: true, free: ["-name", "-iname", "-type", "-path", "-maxdepth", "-mindepth", "-size", "-mtime", "-mmin", "-newer", "-not", "-o", "-a", "-print", "-regex", "-user", "-empty"] },
  xargs: { stop: true, v: "nPIdLsaE", free: ["-0", "-r", "-n", "-P", "--no-run-if-empty", "--null"] }, parallel: { stop: true, v: "jN", free: ["-j", "--jobs", "--will-cite"] },
  openssl: { long: true, free: ["-r", "-hex", "-sha1", "-sha256", "-sha384", "-sha512", "-md5", "-in", "-out"] },
  git: { v: "Cc", free: ["-C", "-c", "-q", "--quiet", "-v", "--progress"] },
  pip: { v: "rcdeit", lv: ["--index-url", "--requirement", "--dest"], free: ["-q", "-v", "--quiet", "--no-input", "--disable-pip-version-check", "--no-cache-dir", "--break-system-packages"], same: { "--requirement": "-r", "--dest": "-d" } },
  uv: { free: ["-q", "--quiet"] }, npm: { free: ["--no-save", "--silent", "--quiet", "--no-audit", "--no-fund", "--loglevel", "--save", "-S"] }, yarn: { free: ["--silent", "--non-interactive"] }, pnpm: { free: ["--silent"] },
  pytest: { free: ["-q", "-v", "-vv", "-s", "--quiet", "--verbose"] }, vitest: {}, jest: {}, mocha: {},
  psql: { ...DB, v: DB.v + "cfvLoFR", free: [...DB.free, "-q", "--quiet", "-X", "--no-psqlrc"] }, mysql: DB, mysqldump: DB, pg_dump: { ...DB, v: "hpUdfFjntTNZ", same: { "--file": "-f" } }, pg_restore: { ...DB, v: "hpUfFjntTNL", free: DB.free.filter((x) => x !== "-d" && x !== "--dbname"), same: { "--file": "-f", "--dbname": "-d" } },
  "redis-cli": { v: "hpasnu", free: ["-h", "-p", "-a", "-s", "-n", "-u", "--no-auth-warning"] },
  ffmpeg: { long: true, free: ["-nostdin", "-loglevel", "-hide_banner", "-y", "-n", "-v", "-stats", "-nostats"] },
  soffice: { free: ["--headless", "--norestore", "--nologo", "--nofirststartwizard"], drop: /^-env:/, attached: true },
  optipng: { long: true, free: ["-quiet"], drop: /^-o\d$/ }, convert: { long: true }, gm: { long: true },
  pandoc: { v: "oftV", same: { "--output": "-o" } }, tsc: { lv: ["--target", "--module"], free: ["--target", "--module", "-t", "-m"] },
  prettier: { free: ["--log-level"], same: { "-w": "--write" } }, black: { free: ["-q", "--quiet"] }, ruff: { free: ["-q", "--quiet"] },
  perl: { free: [] }, systemctl: { free: ["-q", "--quiet", "--no-pager"] }, "ssh-keygen": { v: "tbCNfInsPOmV", free: ["-q", "-C", "-N", "-t", "-b"] },
  ls: { free: ["--color"] }, stat: { v: "cf", same: { "--format": "-c" } }, tesseract: { v: "l", free: ["-l", "--dpi", "--psm", "--oem"] }, tee: { same: { "--append": "-a" } },
  gpg: { free: ["--batch", "--no-tty"] }, cargo: { free: ["-q", "--quiet"] }, go: { long: true, free: ["-v", "-race", "-timeout", "-count"] }, du: {}, timeout: {},
  sqlite3: { long: true, free: ["-batch"] }, xmllint: {}, xsltproc: {}, qpdf: {}, pdftotext: { long: true }, sox: {},
  sha256sum: { same: { "--check": "-c" } }, sha512sum: { same: { "--check": "-c" } }, sha1sum: { same: { "--check": "-c" } }, md5sum: { same: { "--check": "-c" } },
  python3: { v: "mc" }, make: { v: "Cfj", free: ["-j", "-C", "-s", "-f"] },
};

/** The options of a command as a set of names, without values, and the other words. */
export function options(name, args) {
  const cfg = OPT[name] || {};
  const set = new Set(), words = [];
  const addOpt = (o) => { o = (cfg.same && cfg.same[o]) || o; if (!(cfg.free || []).includes(o) && !(cfg.drop && cfg.drop.test(o))) set.add(o); };
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--") { words.push(...args.slice(i + 1)); break; }
    if (a === "-" || a === "" || !a.startsWith("-")) {
      if (i === 0 && cfg.bundle && /^[A-Za-z]+$/.test(a)) {      // tar czf out.tar.gz dir
        for (const x of a) { addOpt("-" + x); if (cfg.v.includes(x)) i++; }
        continue;
      }
      words.push(a);
      if (cfg.stop) break;             // what follows belongs to the command that it runs
      continue;
    }
    if (a.startsWith("--")) {
      const long = a.split("=")[0];
      addOpt(long);
      if (!a.includes("=") && (cfg.lv || []).includes(long)) i++;
      continue;
    }
    if (cfg.long || cfg.attached) { addOpt(cfg.attached ? a.replace(/^(-[a-z]{1,2}).*$/, (_, x) => ((cfg.free || []).includes(a) ? a : a.startsWith("-env") || a.startsWith("-bd") ? a : x)) : a); continue; }
    if (/^-\d+$/.test(a)) { addOpt(cfg.number || a); continue; }
    if (name === "wget" && /^-n[vcdHp]$/.test(a)) { addOpt(a); continue; }
    const letters = a.slice(1);
    for (let k = 0; k < letters.length; k++) {
      addOpt("-" + letters[k]);
      if ((cfg.attachedOnly || "").includes(letters[k]) && !/^-?[a-zA-Z]*$/.test(letters.slice(k + 1))) break;     // sed -i.bak
      if ((cfg.v || "").includes(letters[k])) {
        const value = k === letters.length - 1 ? args[++i] : letters.slice(k + 1);
        if (value === "-") words.push("-");        // wget -O- writes to standard output, wget -O file does not
        break;
      }
    }
  }
  return { set, words };
}

// ---- the mode: the part of a command that makes it a different job

const SUBCOMMANDS = new Set(["openssl", "git", "npm", "pnpm", "yarn", "pip", "cargo", "go", "apt", "apt-get", "ruff", "7z", "systemctl", "csvkit", "gm", "vitest", "apk"]);
const KUBE_VALUES = ["-n", "--namespace", "--context", "--kubeconfig", "-l", "-o"];
const DOCKER_RUN_BARE = /^(-[ditPq]+|--(rm|detach|interactive|tty|privileged|init|read-only|publish-all|quiet|no-healthcheck|oom-kill-disable|sig-proxy|disable-content-trust|help))(=.*)?$/;
const DOCKER_GLOBAL = ["-H", "--host", "-c", "--context", "-l", "--log-level", "--config"];

function dockerMode(args) {
  // "docker run -d" and "docker run" are different jobs (the second waits for the program),
  // and so are "docker compose up -d", "docker compose up" and "docker build".
  let i = 0;
  while (i < args.length && args[i].startsWith("-")) i += DOCKER_GLOBAL.includes(args[i]) ? 2 : 1;
  let sub = args[i] || "", rest = args.slice(i + 1);
  if (sub === "container" || sub === "image") { sub = rest[0] || ""; rest = rest.slice(1); }
  if (sub === "buildx" && rest[0] === "build") return "buildx build";
  if (sub === "compose") {
    const k = rest.findIndex((w) => ["up", "down", "build", "run", "start", "pull", "push", "exec", "logs", "ps", "restart", "stop", "config", "create", "rm"].includes(w));
    if (k < 0) return "compose";
    const o = rest.slice(k + 1);
    return "compose " + rest[k] + (rest[k] === "up" && o.some((x) => x === "-d" || x === "--detach") ? " -d" : "") + (o.includes("--wait") ? " --wait" : "");
  }
  if (sub === "run") {
    let detached = false;
    for (let k = 0; k < rest.length && rest[k].startsWith("-"); k++) {     // options of the image's own command do not count
      const bare = DOCKER_RUN_BARE.test(rest[k]);
      if (rest[k] === "--detach" || rest[k] === "--detach=true" || (bare && /^-[a-z]*d/i.test(rest[k]))) detached = true;
      if (!bare && !rest[k].includes("=") && (rest[k].startsWith("--") || rest[k].length === 2)) k++;
    }
    return "run" + (detached ? " -d" : "");
  }
  return sub;
}

export function modeOf(name, args) {
  if (name === "docker") return dockerMode(args);
  if (name === "kubectl") {
    for (let i = 0; i < args.length; i++) {
      if (KUBE_VALUES.includes(args[i])) { i++; continue; }
      if (args[i] === "apply" && /-last-applied$/.test(args[i + 1] || "")) return "apply " + args[i + 1];
      if (!args[i].startsWith("-")) return args[i] + (args.some((x) => x.startsWith("--dry-run")) ? " --dry-run" : "");
    }
    return "";
  }
  if (name === "nginx") return args.includes("-s") ? "-s " + (args[args.indexOf("-s") + 1] || "") : (args.includes("-t") ? "-t" : "");
  if (name === "sqlite3") return args.some((x) => /^\.dump/.test(x)) ? "dump" : "";
  if (name === "python3") { const k = args.indexOf("-m"); return k >= 0 ? "-m " + args[k + 1] : "program"; }
  if (name === "dd") return args.map((x) => x.split("=")[0]).filter((x) => !["bs", "count", "status"].includes(x)).sort().join(" ");
  if (name === "uv") { const w = args.filter((x) => !x.startsWith("-")); return w[0] === "pip" ? "pip " + (w[1] || "") : w[0] || ""; }
  if (name === "bun" || name === "deno") {
    const w = args.find((x) => !x.startsWith("-")) || "";
    return args[0] === "-e" || w === "eval" || /\.[cm]?[jt]sx?$/.test(w) ? "program" : w;
  }
  if (SUBCOMMANDS.has(name)) {
    let sub = "", k = 0;
    for (; k < args.length; k++) {
      if (["git", "go"].includes(name) && (args[k] === "-C" || args[k] === "-c")) { k++; continue; }
      if (!args[k].startsWith("-")) { sub = args[k]; break; }
    }
    if (name === "npm" && ["i", "add"].includes(sub)) sub = "install";
    if (name === "yarn" && sub === "") sub = "install";
    if (["npm", "pip"].includes(name) && sub === "install") {
      // a named package, the packages of this project, or a folder
      const w = options(name, args.slice(k + 1)).words;
      sub += w.length ? (/^[./]|^https?:|^git\+/.test(w[0]) ? " folder" : " package") : " project";
    }
    return sub;
  }
  return null;
}

// These run a program that the user wrote. What we tested is a small program of our own.
export const RUNNERS = new Set(["node", "ruby", "php", "lua", "tclsh", "Rscript", "guile", "sbcl", "swipl", "ocaml", "escript", "elixir", "java", "mono", "deno", "bun", "erl", "ghc", "go"]);
const OUTPUT_FAULTS = new Set(["dev-full", "disk-full", "disk-full-middle", "file-size-limit", "read-only-dir"]);
const TO_NOWHERE = /^\/dev\/(null|stderr|stdout|tty|fd\/\d+)$/;
const toFile = (c) => c.redirects.some((r) => /^(>|>>|>\||&>|&>>)$/.test(r.op) && r.target && !TO_NOWHERE.test(r.target) && (r.fd === "" || r.fd === "1"));
const REMOTE = /^[a-z+]+:\/\/|^([\w.-]+@)?[\w.-]+:(?!\\)/i;

/** The user's own program, for example "python3 app.py", "perl script.pl" or "node -e ...". */
export function runsOwnProgram(name, args) {
  if (name === "python3") return modeOf(name, args) === "program";
  if (name === "perl") { const s = options(name, args).set; return !(s.has("-p") || s.has("-n")); }
  if (name === "ruby") return !args.some((a) => /^-[a-z]*[pn]/.test(a));
  return RUNNERS.has(name) || name === "app";
}

const cache = new Map();
function testedCommand(entry) {
  if (!cache.has(entry.command)) cache.set(entry.command, parse(entry.command || ""));
  return cache.get(entry.command);
}

/** Was this case tested in the same form as command c? If not, its result must not be shown for c. */
export function sameForm(c, entry) {
  const tested = testedCommand(entry);
  const mine = program(c.argv), name = canonical(mine.name);
  const t = tested.find((x) => canonical(program(x.argv).name) === name);
  if (!t) return false;
  const theirs = program(t.argv);
  if (t.pipeSize > 1 && t.pipePos === 0) return false;                                  // the pipe rules speak about these
  if (t.pipePos > 0 && !(c.pipePos > 0)) return false;
  // Tested while writing its output into a file: that says nothing when the output goes to the screen or a pipe.
  if (OUTPUT_FAULTS.has(entry.fault) && toFile(t) !== toFile(c)) return false;
  // Tested with a file written from inside the program text (awk '{print > "x"}', sed -n 's/a/b/w x').
  const inside = (argv) => argv.some((a) => /\s/.test(a) && (/>\s*"/.test(a) || /\/w \S/.test(a)));
  if (inside(t.argv) !== inside(c.argv)) return false;
  // Tested with commands on standard input (mysql db < file).
  const stdin = (x) => x.redirects.some((r) => /^<{1,3}$/.test(r.op)) || x.pipePos > 0;
  if (["mysql", "psql", "sqlite3", "redis-cli"].includes(name) && stdin(t) !== stdin(c)) return false;
  if (runsOwnProgram(name, mine.args) || runsOwnProgram(name, theirs.args)) return false;
  if (modeOf(name, mine.args) !== modeOf(name, theirs.args)) return false;
  if (["docker", "kubectl", "nginx", "dd", "make"].includes(name)) return true;
  const a = options(name, mine.args), b = options(name, theirs.args);
  if (["scp", "rsync", "git"].includes(name) && a.words.some((w) => REMOTE.test(w)) !== b.words.some((w) => REMOTE.test(w))) return false;
  const last = (o) => o.words[o.words.length - 1] || "";
  if (["scp", "rsync"].includes(name) && REMOTE.test(last(a)) !== REMOTE.test(last(b))) return false;       // to or from the other machine
  // A media tool does another job for another kind of file.
  if (["ffmpeg", "convert", "gm", "sox"].includes(name) && last(a).split(".").pop() !== last(b).split(".").pop()) return false;
  if (name === "cargo" && (a.words.length > 1) !== (b.words.length > 1)) return false;       // cargo test NAME
  if (a.words.includes("-") !== b.words.includes("-")) return false;       // "-" is standard input or output
  return a.set.size === b.set.size && [...a.set].every((o) => b.set.has(o));
}

/** "git reset" when only other git commands were tested; "" when the program has no subcommands. */
export function subcommand(c) {
  const p = program(c.argv), name = canonical(p.name);
  return SUBCOMMANDS.has(name) || ["docker", "kubectl", "uv", "bun", "deno"].includes(name) ? modeOf(name, p.args).replace(/ (package|project|folder)$/, "") : "";
}

/** How far apart two forms are, to show the nearest tested ones first. */
export function distance(c, entry) {
  const t = testedCommand(entry).find((x) => canonical(program(x.argv).name) === canonical(program(c.argv).name));
  if (!t) return 99;
  const n = canonical(program(c.argv).name), a = options(n, program(c.argv).args), b = options(n, program(t.argv).args);
  let d = modeOf(n, program(c.argv).args) === modeOf(n, program(t.argv).args) ? 0 : 5;
  for (const o of a.set) if (!b.set.has(o)) d++;
  for (const o of b.set) if (!a.set.has(o)) d++;
  return d;
}
