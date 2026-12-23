// How often does the Claude Code hook speak on ordinary commands?
//
//   node tools/hook_rate.mjs /path/to/tldr-pages/tldr
//
// The corpus is every example command in tldr-pages (pages/common and pages/linux),
// a large set of commands that people really type. tldr-pages is CC BY 4.0:
// https://github.com/tldr-pages/tldr. Placeholders like {{path/to/file}} become
// plain words. Each command is given to the hook as if it had ended with 0.
// The result goes to data/hook-rate.json.

import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { hook } from "../bin/said-ok.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const tldr = process.argv[2];
if (!tldr) { console.error("give the path to a tldr-pages checkout"); process.exit(2); }

const commands = [];
for (const section of ["common", "linux"]) {
  const dir = join(tldr, "pages", section);
  for (const f of readdirSync(dir).sort()) {
    if (!f.endsWith(".md")) continue;
    for (const line of readFileSync(join(dir, f), "utf8").split("\n")) {
      const m = /^`(.+)`$/.exec(line.trim());
      if (m) commands.push(m[1].replace(/\{\{\[?([^}\]|]*)[^}]*\}\}/g, (_, a) => a || "x"));
    }
  }
}

const spoke = [];
const t0 = process.hrtime.bigint();
for (const c of commands) {
  const out = hook({ hook_event_name: "PostToolUse", tool_name: "Bash", tool_input: { command: c }, tool_response: {} });
  if (out) spoke.push({ command: c, said: out.hookSpecificOutput.additionalContext });
}
const ms = Number(process.hrtime.bigint() - t0) / 1e6;

let commit = "unknown";
try { commit = execFileSync("git", ["-C", tldr, "rev-parse", "HEAD"], { encoding: "utf8" }).trim(); } catch {}

const result = {
  about: "How often the Said OK hook speaks, measured on every example command of tldr-pages (CC BY 4.0, https://github.com/tldr-pages/tldr), as if each had ended with exit code 0.",
  corpus: { name: "tldr-pages, pages/common and pages/linux", commit, commands: commands.length },
  spoke: spoke.length,
  rate_percent: Math.round((spoke.length / commands.length) * 10000) / 100,
  average_ms_per_command: Math.round((ms / commands.length) * 1000) / 1000,
  examples: spoke,
};
writeFileSync(join(ROOT, "data", "hook-rate.json"), JSON.stringify(result, null, 1) + "\n");
console.log(`${commands.length} commands, hook spoke on ${spoke.length} (${result.rate_percent}%), ${result.average_ms_per_command} ms each`);
