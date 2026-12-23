# Progress

This file is the memory of the project. If everything else is lost, this file and the git history are enough to continue.

## Done

- 2026-12-23 Stage 1: searched for prior work. See PRIOR-ART.md. Nobody publishes a tested, repeated, environment-fault table of everyday commands with tested cures. VantixOps/silent-failures (11 shell pitfalls) and a lifehacker.dev article (9 commands, mostly single runs) are the closest.

- 2026-12-23 Stage 2 (mostly): METHOD.md written before testing. Breaker built (breaker/, ./break). 23 cases, 14 tools, 5 kinds of fault. Every rule of METHOD.md is enforced in code: good runs first, checker self-test after every good run, proof of the fault, exit code read two ways, recorder test (0, 1, 2, 134, 137), repeats, versions, uid 1000, network off, raw records with strace logs. Result on Ubuntu 24.04: 6 of 16 commands said 0 when the job was not done (curl on 404/500, node console.log on a full disk, cat in a pipe, find -exec \;, a for loop). All 8 lying results are documented behaviour. A working cure was tested for each. 14 cases honest. GitHub Actions `check` passed with a real case on GitHub's machine.

- 2026-12-23 Stage 3: about 100 commands. New families: data tools (sed, awk, grep, cut, tr, head, tail, uniq, base64, tee, iconv, paste, dd, xxd, perl, ls), compressors, damaged input, copies onto a full disk, read-only folders, 12 languages (C, C++, Go, Rust, Java, Ruby, PHP, Perl, Python, Node), shell forms (;, $( ), tee, set -e, sh, while, make, parallel), downloads (curl | bash, curl -O, aria2c, no-length cuts), databases (psql, pg_dump, mysql, mysqldump, sqlite3, on servers inside the container), test runners (pytest, unittest, node --test, jest, vitest, mocha, go test, cargo test), package managers (pip, npm, apt-get update with a local mirror).
- 2026-12-23 First public repeat on GitHub Actions: Alpine (BusyBox) gave new lies: BusyBox awk and grep end with 0 when their output cannot be written. Checked by hand too.
- 2026-12-23 Stage 4 (first version): lookup tool `bin/said-ok.mjs` (no dependencies), MCP server (same file, `mcp`), Claude Code plugin (`.claude-plugin/`, `skills/`, `hooks/`), site `docs/index.html` and `docs/llms.txt`, `AGENTS.md`. Hook measured on all 31,216 tldr-pages examples: speaks on 18. Lookup and hook tests in `tests/lookup.test.mjs`.

## Now

- Full repeats of the package-manager cases; then a full re-run of every Ubuntu case on the final image, so all Ubuntu results come from one image.
- A public repeat on GitHub for Debian and Alpine with all cases.
- Waiting for the owner: GitHub Pages must be switched on (Settings, Pages, Deploy from a branch, main, /docs). Tools here cannot change repository settings.

## Next

- Stage 5: the systematic sweep (fail each system call in turn with strace --inject) for the most used commands.
- Stage 6: more commands toward 300, macOS runners.
- Stage 7: the attack (AUDIT.md).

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
- **strace for fault injection and for proof.** It works on any program, including Go and static binaries, and its log line `(INJECTED)` is the proof that the fault happened.
