# Handover

For the Claude who looks after the owner's other projects.

## What exists

Said OK is public at https://github.com/NavjotSingh-ca/said-ok (tested on Ubuntu 24.04, Debian 12 and Alpine 3.21, some faults on macOS 26; the numbers are in README.md). It tests which commands end with 0 when the job was not done, under deliberate faults, with proof, repeats and raw records, and a tested check for most lies. It has:

- the data: `data/commands.json` and `.csv` (CC0), `data/sweep.json` (stage 5), `data/agent-trial.json` (stage 8)
- the breaker: `./break` (Docker), `breaker/`
- the lookup tool, MCP server and Claude Code plugin with a hook: `bin/said-ok.mjs`, `.claude-plugin/`, `hooks/`, `skills/`
- the site: `docs/` (not live yet, see below)
- `METHOD.md`, `AUDIT.md`, `PROGRESS.md` (the state of the work), `drafts/` (reports for makers, not sent)
- `data/from-zero/`: 20 lies picked at random and repeated from zero on GitHub
- `release/`: the release, prepared and not published (`RELEASE.md` has the steps), and `server.json` for the MCP registry
- workflows: `check` (every push, including a clean npm install), `repeat` (weekly sample, all cases on request, opens an issue in this repository when a result changes), `macos` (the faults that need no strace), `site-check` (the site in a real browser)

## Buttons the owner should press

1. Turn on GitHub Pages: GitHub, NavjotSingh-ca/said-ok, Settings, Pages, Source "Deploy from a branch", Branch main, folder /docs, Save. The tools used to build this project cannot change repository settings.
2. The release: follow `release/RELEASE.md` (a GitHub release, `npm publish`, then `mcp-publisher publish`). Each step needs the owner's own account; no key is in the repository.
3. Any report in `drafts/` that the owner wants sent. Nothing has been sent.

## How the projects could point to each other

Halfway answers "a command was killed, is it safe to run again?". Said OK answers "a command ended by itself with 0, did it really work?". Real Limits answers "what limit will this software hit?", and a limit (file size, open files, a full disk) is often the fault that makes a command lie, so Said OK pages could link to the matching Real Limits entry. homebound keeps an agent inside its folder; its hook and Said OK's hook could share one install guide. Each README could carry one line "If you got here because..., see ...". Not done; this is a suggestion only.
