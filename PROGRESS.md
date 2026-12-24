# Progress

This file is the memory of the project. If everything else is lost, this file and the git history are enough to continue.

## Done

- 2026-12-23 Stage 1: searched for prior work. See PRIOR-ART.md. Nobody publishes a tested, repeated, environment-fault table of everyday commands with tested cures. VantixOps/silent-failures (11 shell pitfalls) and a lifehacker.dev article (9 commands, mostly single runs) are the closest.

- 2026-12-23 Stage 2 (mostly): METHOD.md written before testing. Breaker built (breaker/, ./break). 23 cases, 14 tools, 5 kinds of fault. Every rule of METHOD.md is enforced in code: good runs first, checker self-test after every good run, proof of the fault, exit code read two ways, recorder test (0, 1, 2, 134, 137), repeats, versions, uid 1000, network off, raw records with strace logs. Result on Ubuntu 24.04: 6 of 16 commands said 0 when the job was not done (curl on 404/500, node console.log on a full disk, cat in a pipe, find -exec \;, a for loop). All 8 lying results are documented behaviour. A working cure was tested for each. 14 cases honest. GitHub Actions `check` passed with a real case on GitHub's machine.

- 2026-12-23 Stage 3: about 100 commands. New families: data tools (sed, awk, grep, cut, tr, head, tail, uniq, base64, tee, iconv, paste, dd, xxd, perl, ls), compressors, damaged input, copies onto a full disk, read-only folders, 12 languages (C, C++, Go, Rust, Java, Ruby, PHP, Perl, Python, Node), shell forms (;, $( ), tee, set -e, sh, while, make, parallel), downloads (curl | bash, curl -O, aria2c, no-length cuts), databases (psql, pg_dump, mysql, mysqldump, sqlite3, on servers inside the container), test runners (pytest, unittest, node --test, jest, vitest, mocha, go test, cargo test), package managers (pip, npm, apt-get update with a local mirror).
- 2026-12-23 First public repeat on GitHub Actions: Alpine (BusyBox) gave new lies: BusyBox awk and grep end with 0 when their output cannot be written. Checked by hand too.
- 2026-12-23 Stage 4 (first version): lookup tool `bin/said-ok.mjs` (no dependencies), MCP server (same file, `mcp`), Claude Code plugin (`.claude-plugin/`, `skills/`, `hooks/`), site `docs/index.html` and `docs/llms.txt`, `AGENTS.md`. Hook measured on all 31,216 tldr-pages examples: speaks on 18. Lookup and hook tests in `tests/lookup.test.mjs`.

- 2026-12-23 Stage 5: the sweep. One kind of system call at a time fails on each command's own data (strace --inject), for 68 commands, 5 runs per point. Results in data/sweep.json, kept apart from the main table. METHOD.md "The sweep" says how points are chosen.
- 2026-12-23 Stage 6: toward 300 commands. More data tools, archives, media (ffmpeg, sox, ImageMagick, pdftotext, pandoc, qpdf), in-place edits, file operations, other shells (zsh, ksh, fish, BusyBox sh), more shell forms (wait, set -e with if, source, local), checksum and signature checks, git, more languages (Lua, Tcl, R, OCaml, Erlang, Elixir, C#, Fortran, Pascal, Ada, Haskell, Nim, Guile, Lisp, Prolog), package managers (pip -r, pip download, uv, npm ci, yarn, pnpm), formatters and build tools (black, ruff, prettier, tsc, esbuild), everyday forms of common commands. New lies were also repeated by hand without strace (tools/confirm_without_strace.sh). Draft reports for 9 makers are in drafts/ (not sent).
- 2026-12-23 Stage 7: AUDIT.md, the attack on our own work.
- 2026-12-23 Stage 8: 40 scripts by fresh AI agents, 20 with the lookup and 20 without, scored under faults (tools/agent_trial/, data/agent-trial.json).
- 2026-12-23 Lookup bug found by a new test and fixed: a second `case "go":` made the go test rule unreachable.

## Where it stands (2026-12-23): finished

Version 0.2.0. Nothing is half-built, and nothing runs by itself. The project can be left alone.

Last round (AUDIT.md section 14 has the details):

- The lookup has a real shell reader and shows a result only for the same form of a command. `tests/real-lines.json` holds 329 lines with answers checked by hand.
- Broken tests are out of the data. They had added two commands to the count.
- The three GitHub workflows that ran every week (repeat, host, macos) now run only when someone starts them. The tested systems are fixed releases that get only small updates, so a weekly run would mostly report its own trouble, and nobody would read it. GitHub also turns off timed workflows in a public repository after 60 days without activity.
- `repeat` no longer opens issues. It writes its report on the page of the run, tests a different result a second time, and calls it changed only if it is still different.
- The search box on the site gives the same answer as the command line tool.
- The apk test is removed. Its good runs failed on GitHub (apk kept an older package list), and we could not repeat that here. The code is in git history: commit 7f3ab00.

## Left out on purpose

Each of these is named as not tested in README.md.

- esbuild: our checker looked for `1000`, and esbuild writes `1e3`. The checker is fixed. On this machine, outside the container, the test then worked and esbuild was honest, 5 of 5. That is not a published result. To get one: push, then run the `repeat` workflow with `esbuild--disk-full-middle`, copy the raw records to `data/raw/`, and build.
- scp on Alpine: the image has no scp client.
- terraform, dnf, poetry, gem, composer, Maven, Gradle, mongosh, DuckDB, cosign: each needs a server, a registry or a package that our images do not have.
- pnpm on a cut download on Ubuntu: each run hangs for about 5 minutes.
- A tested check for `tsc --outDir` on a full disk and for `kubectl apply`.
- npm and the MCP registry: the owner's steps, in release/RELEASE.md.

## Done in the fourth round (2026-12-23)

- scp to a full disk on our own SSH server, with the SFTP protocol and the old one: honest on Ubuntu and Debian.
- make with a pipe on macOS (GNU make 3.81): `make SHELL='/bin/bash -o pipefail'` catches it, 5 of 5.
- kubectl apply with a program that dies at once, on a kind cluster on a GitHub machine: ends with 0, and kubectl rollout status right after it also ended with 0 (0 of 5 caught), so there is no tested check yet.

## Done in the third round (2026-12-23, after "Keep working")

- nginx -s reload ends with 0 when the new configuration cannot be put in place (a port already taken); nginx -t does not catch it, the error log does. On all three Linux systems.
- systemctl start ends with 0 when the service's program dies at once (GitHub machine, documented).
- Bun ends with 0 when its console output cannot be written; Deno is honest (Deno is not on Alpine).
- Tested checks for most lies that had none: the sign-in page, the cut download (publisher's checksum), optipng, zcat into sort, python -m unittest with no tests (Debian), ffmpeg (-xerror), BusyBox tools (pipe through cat), wget into tar on macOS. tsc and make on macOS still have none.
- A second pick of 20 random lies, including the newest and macOS, repeated from zero: 20 of 20 still lie (data/from-zero/picked-2.json).
- The lookup finds programs by a command's label too, and skips sudo.

## The plan's "finished means", item by item (2026-12-23)

- Met: at least 300 commands (README has the count, from the data).
- Met: every published lie has proof, raw records, 5 repeats, versions and a one-line repeat command (checked by a script over data/commands.json).
- Met, with a caveat: every cure was tested both ways; lies with no tested check say "no short check found yet", not "no short check works", because we have not shown that none exists.
- Met: 20 random lies repeated from zero on GitHub, twice (data/from-zero); the second pick includes the newest entries and macOS.
- Met: lookup, MCP server, hook and plugin are tested from a clean install on every push (check workflow); the site in a real browser (site-check workflow).
- Met: results repeated in public on GitHub Actions (repeat, macos and host workflows).
- Met as far as we know: PRIOR-ART, METHOD, AUDIT, PROGRESS and HANDOVER were updated today; nobody but Claude has read them yet.
- Met for README, site and release notes (built from the data, numbers between markers). AUDIT.md and PROGRESS.md have a few numbers written by hand from the data.
- Met: release prepared; the owner published the GitHub release v0.1.0 on 2026-12-23. npm and the MCP registry are not published yet.

## Done in stage 10 (going around again)

- New faults: 403, 429, a sign-in page sent with 200, a file size limit, too few open files. curl saves 403 and 429 pages as the file; curl, wget and aria2c save a sign-in page; Node, Go and Java say OK when a file size limit cuts their output; too few open files is reported by every command we tried (sort -m works around it).
- redis-cli < file says OK when a command in the middle fails, and its -e option does not change that (draft report in drafts/, not sent). pg_restore is honest on a cut dump and a full disk.
- The sweep now covers 100 commands; 31 said 0 when one call failed.
- Draft reports (not sent) for GNU strings, GNU parallel, BusyBox and redis-cli.
- Docker: `docker run -d` and `docker compose up -d` say OK when the program in the container dies at once (documented; `--wait`, or asking Docker a moment later, catches it); `docker build` is honest. These run on a fresh GitHub machine (host workflow), because our containers have no Docker daemon.
- LibreOffice (`soffice --convert-to`) says OK and writes no PDF on a full disk or a read-only folder, on all three Linux systems; Tesseract says OK when its text cannot be written; yq is honest. Checks were tested for each lie.
- Second attack (AUDIT.md section 13): one proof hit the wrong file and was fixed; the lookup mixed up docker forms and was fixed; 20 random honest results were swept call by call, and 6 said 0 at some call; secrets scan clean.
- The check workflow now validates a clean copy of the Claude Code plugin and runs its hook and MCP server the way the plugin files say.

## Done in stage 9 so far

- Clean install of the npm package in a fresh Node 18 container: found and fixed a bug (run through npm's link, as npx runs it, the tool printed nothing). The check workflow now does this clean install on every push.
- Every Ubuntu result run again on one final image (2790df82); no verdict changed. (Later cases, from LibreOffice on, come from a newer image with more packages; each record names its image.)
- Three case ids renamed that differed only by capital letters (they clash on macOS and Windows file systems); a test now prevents it.
- 31 more everyday command forms, which takes the total past 300 (strings and GNU parallel are new lies; a pipe to cat catches both).
- 20 lies picked at random and repeated from zero on GitHub: 20 of 20 still lie (data/from-zero).
- The site looked at in a real browser on GitHub (site-check workflow): no sideways scroll, search works, no outside requests, no axe-core WCAG A/AA problems.
- Release prepared and not published: release/RELEASE.md, release/NOTES.md, server.json, mcpName in package.json.

## Decisions and why

- **sudo commands run without strace** (a traced program loses its setuid rights, so sudo cannot work under strace). For those, the exit code is still read two ways: from the process, and by a separate shell that started the command. Proof of the fault comes from our own server's log.
- **Cases that need a program the system does not have** (apt-get on Alpine) are recorded as "not applicable" and not published.
- **Trial runs with fewer repeats are never published**: tools/build_data.py skips any record with fewer than 5 runs (30 for network cuts).
- **The hook reads the output** for faults that show there (no test files, apt warnings, psql ERROR), so it stays quiet on the common case where the command really worked.
- **"# fail 0" counts as a message** under METHOD.md's word list, so node --test's empty run is a "quiet lie". The rule is generous to makers and was fixed before testing; it is kept as written.

- **Local tests run on Ubuntu 24.04, not Debian.** This build machine cannot reach Debian's or Alpine's package mirrors (its network policy blocks them), but it can reach Ubuntu's. Ubuntu uses the same GNU tools as Debian. Debian and Alpine results come from GitHub Actions, which can reach their mirrors.
- **`bash -c` for every command**, because most AI agents run commands that way. Other shells will be separate cases.
- **A message counts if anything is printed on stderr.** Generous to the makers: a lie with any warning is a "quiet lie", not a "silent lie".
- **Every run is traced by strace**, the good runs too, so a good run and a fault run differ only by the fault. strace also gives a second reading of the exit code.
- **Cures**: a cure only counts as working when it caught every faulty run and had no false alarm in the good runs. A cure that fails is published too (the "file is not empty" check misses a disk that fills in the middle).
- **Parser bug found and fixed before publishing**: strace splits a call over two lines when processes interleave. The first proof parser missed those lines and marked 2 runs "Not a test". Fixed (join_resumed) and covered by a unit test; all cases were run again.

- **Repository created private.** The tool we use can only create private repositories, and cannot change settings. The owner has to switch it to public (Settings, General, Danger zone, Change visibility). GitHub Pages needs that too.
- **Breaker written in Python 3 with no dependencies**, run inside Docker containers. Python is on every test image we need (or easy to add), and the checker must not depend on the tool it checks.
- **Lookup tool in Node.js with no dependencies**, so `npx` works, like the neighbour project Halfway.
- **No timed runs** (2026-12-23): see "Where it stands".
- **strace for fault injection and for proof.** It works on any program, including Go and static binaries, and its log line `(INJECTED)` is the proof that the fault happened.
