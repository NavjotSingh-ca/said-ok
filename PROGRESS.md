# Progress

This file is the memory of the project. If everything else is lost, this file and the git history are enough to continue.

## Done

- 2026-12-23 Stage 1: searched for prior work. See PRIOR-ART.md. Nobody publishes a tested, repeated, environment-fault table of everyday commands with tested cures. VantixOps/silent-failures (11 shell pitfalls) and a lifehacker.dev article (9 commands, mostly single runs) are the closest.

## Now

- Stage 2: METHOD.md, then the breaker with 10 commands and 5 faults, every rule of the method enforced by code.

## Next

- Stage 3: first 100 commands with cures.
- Stage 4: lookup tool, site, MCP server, Claude Code plugin and hook. First usable version.

## Decisions and why

- **Repository created private.** The tool we use can only create private repositories, and cannot change settings. The owner has to switch it to public (Settings, General, Danger zone, Change visibility). GitHub Pages needs that too.
- **Breaker written in Python 3 with no dependencies**, run inside Docker containers. Python is on every test image we need (or easy to add), and the checker must not depend on the tool it checks.
- **Lookup tool in Node.js with no dependencies**, so `npx` works, like the neighbour project Halfway.
- **strace for fault injection and for proof.** It works on any program, including Go and static binaries, and its log line `(INJECTED)` is the proof that the fault happened.
