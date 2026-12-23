# Progress

This file is the memory of the project. If everything else is lost, this file and the git history are enough to continue.

## Done

- 2026-12-23 Stage 1: searched for prior work. See PRIOR-ART.md. Nobody publishes a tested, repeated, environment-fault table of everyday commands with tested cures. VantixOps/silent-failures (11 shell pitfalls) and a lifehacker.dev article (9 commands, mostly single runs) are the closest.

- 2026-12-23 Stage 2 (mostly): METHOD.md written before testing. Breaker built (breaker/, ./break). 23 cases, 14 tools, 5 kinds of fault. Every rule of METHOD.md is enforced in code: good runs first, checker self-test after every good run, proof of the fault, exit code read two ways, recorder test (0, 1, 2, 134, 137), repeats, versions, uid 1000, network off, raw records with strace logs. Result on Ubuntu 24.04: 6 of 16 commands said 0 when the job was not done (curl on 404/500, node console.log on a full disk, cat in a pipe, find -exec \;, a for loop). All 8 lying results are documented behaviour. A working cure was tested for each. 14 cases honest. GitHub Actions `check` passed with a real case on GitHub's machine.

## Now

- Stage 2: waiting for `wget -O` with a cut connection (wget retries about 20 times, so each run takes minutes) and for the first public repeat on GitHub (Debian, Alpine, Ubuntu, all cases).
- Stage 3 starts: more faults (login page with 200, read-only folder, input cut short, bad SQL row, tests not found) and more families (packages, databases, git, test runners).

## Next

- Stage 3: first 100 commands with cures.
- Stage 4: lookup tool, site, MCP server, Claude Code plugin and hook. First usable version.

## Decisions and why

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
