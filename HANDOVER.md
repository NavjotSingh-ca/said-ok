# Handover

For the Claude who looks after the owner's other projects.

## What exists

Said OK is public at https://github.com/NavjotSingh-ca/said-ok (tested on Ubuntu 24.04, Debian 12 and Alpine 3.21, some faults on macOS 26; the numbers are in README.md). It tests which commands end with 0 when the job was not done, under deliberate faults, with proof, repeats and raw records, and a tested check for most lies. It has:

- the data: `data/commands.json` and `.csv` (CC0), `data/sweep.json` (stage 5), `data/agent-trial.json` (stage 8)
- the breaker: `./break` (Docker), `breaker/`
- the lookup tool, MCP server and Claude Code plugin with a hook: `bin/said-ok.mjs`, `.claude-plugin/`, `hooks/`, `skills/`
- the site: `docs/`, live at https://navjotsingh-ca.github.io/said-ok/
- `METHOD.md`, `AUDIT.md`, `PROGRESS.md` (the state of the work), `drafts/` (reports for makers, not sent)
- `data/from-zero/`: 20 lies picked at random and repeated from zero on GitHub
- `release/`: the release steps (`RELEASE.md`); the GitHub release v0.1.0 is out, npm and the MCP registry are not; `server.json` is for the MCP registry
- workflows: `check` (every push, including a clean npm install and a clean copy of the plugin), `host` (Docker cases, on the GitHub machine itself), `repeat` (weekly sample, all cases on request, opens an issue in this repository when a result changes), `macos` (the faults that need no strace), `site-check` (the site in a real browser)

## How to repeat it

`git clone`, then `./break run CASE-ID` (needs Docker and Python 3). Every published lie has its own one-line command in `data/commands.json` (`repeat`). On GitHub: run the `repeat` workflow with a list of case ids.

## What is weak

- macOS: only server errors, cut downloads and failing steps; we found no way to make and prove a full disk there (see METHOD.md).
- Docker, systemctl, kubectl, nginx, Bun, scp, LibreOffice and Tesseract are new and tested on fewer systems than the rest. The apk test is broken and unpublished. Work stopped on 2026-12-23 at the owner's word; PROGRESS.md "Next" lists what is left.
- The sweep shows that some "honest" results lie under other faults (AUDIT.md section 13).
- No person has reviewed the work yet; the second check was another Claude.

## Buttons the owner should press

1. Done: GitHub Pages is on.
2. The release: the GitHub release v0.1.0 is done. Left in `release/RELEASE.md`: `npm publish` (from the tag), then `mcp-publisher publish`. Each step needs the owner's own account; no key is in the repository.
3. Any report in `drafts/` that the owner wants sent. Nothing has been sent.

## How the projects could point to each other

Halfway answers "a command was killed, is it safe to run again?". Said OK answers "a command ended by itself with 0, did it really work?". Real Limits answers "what limit will this software hit?", and a limit (file size, open files, a full disk) is often the fault that makes a command lie, so Said OK pages could link to the matching Real Limits entry. homebound keeps an agent inside its folder; its hook and Said OK's hook could share one install guide. Each README could carry one line "If you got here because..., see ...". Said OK's README now has a "Works well with" table and its marketplace lists the other projects; they were added in commits bb8cf1f and a394d82, outside the stage work that built the rest.
