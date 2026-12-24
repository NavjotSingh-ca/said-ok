# Handover

For the Claude who looks after the owner's other projects.

## What exists

Said OK is public at https://github.com/NavjotSingh-ca/said-ok (tested on Ubuntu 24.04, Debian 12 and Alpine 3.21, some faults on macOS 26; the numbers are in README.md). It tests which commands end with 0 when the job was not done, under deliberate faults, with proof, repeats and raw records, and a tested check for most lies. It has:

- the data: `data/commands.json` and `.csv` (CC0), `data/sweep.json` (stage 5), `data/agent-trial.json` (stage 8)
- the breaker: `./break` (Docker), `breaker/`
- the lookup tool, MCP server and Claude Code plugin with a hook: `bin/` (`said-ok.mjs` is the program), `.claude-plugin/`, `hooks/`, `skills/`
- the site: `docs/`, live at https://navjotsingh-ca.github.io/said-ok/; its search box runs a copy of the lookup (`docs/lookup/`)
- `METHOD.md`, `AUDIT.md`, `PROGRESS.md` (the state of the work), `drafts/` (reports for makers, not sent)
- `data/from-zero/`: 20 lies picked at random and repeated from zero on GitHub
- `release/`: the release steps (`RELEASE.md`). The GitHub release v0.1.0 is out. Version 0.2.0 is ready and not released. npm and the MCP registry have nothing yet; `server.json` is for the MCP registry

## What runs by itself

- `check` on every push and pull request: all tests, a clean npm install, a clean copy of the plugin, "is everything built from the data", and one real case.
- `site-check` when `docs/` changes on main: the site in a real browser. Its pictures go to the branch `site-check`, always as one commit.
- GitHub Pages after a push to main.

Nothing runs on a timer. These run only when someone starts them (Actions, Run workflow):

- `repeat`: any cases, a small sample, or all, on Ubuntu, Debian and Alpine. The report is on the page of the run. It opens no issues.
- `host`: Docker, systemctl and kubectl, on the GitHub machine itself.
- `macos`: the faults that need no strace.

They keep their raw records on branches named `results-...`. No result goes into the data by itself: someone has to copy it to `data/raw/` and build. There are over 40 such branches from the first day. They can all be deleted; what counts is in `data/raw/`.

No secrets or keys are used, only the token that GitHub gives each run.

## How to repeat it

`git clone`, then `./break run CASE-ID` (needs Docker and Python 3). Every published lie has its own one-line command in `data/commands.json` (`repeat`). On GitHub: run the `repeat` workflow with a list of case ids.

## What is weak

- macOS: only server errors, cut downloads and failing steps; we found no way to make and prove a full disk there (see METHOD.md).
- Docker, systemctl, kubectl, nginx, Bun, scp, LibreOffice and Tesseract are tested on fewer systems than the rest. PROGRESS.md "Left out on purpose" lists what is not tested.
- Results are for the versions in each record. They will get old. Nothing is wrong when a newer version answers differently; run the case again and put the new record in place of the old one.
- The sweep shows that some "honest" results lie under other faults (AUDIT.md section 13).
- No person has reviewed the work yet; the second check was another Claude.

## Buttons the owner should press

1. Done: GitHub Pages is on.
2. Optional: release 0.2.0, then `npm publish`, then `mcp-publisher publish`, in that order. The steps are in `release/RELEASE.md`. Each needs the owner's own account; no key is in the repository. The plugin and `npx github:...` work without any of them.
3. Close issues 1 and 2. Both were false alarms from our own repeat (AUDIT.md section 14).
4. Any report in `drafts/` that the owner wants sent. Nothing has been sent.

## How the projects could point to each other

Halfway answers "a command was killed, is it safe to run again?". Said OK answers "a command ended by itself with 0, did it really work?". Real Limits answers "what limit will this software hit?", and a limit (file size, open files, a full disk) is often the fault that makes a command lie, so Said OK pages could link to the matching Real Limits entry. homebound keeps an agent inside its folder; its hook and Said OK's hook could share one install guide. Each README could carry one line "If you got here because..., see ...". Said OK's README now has a "Works well with" table and its marketplace lists the other projects; they were added in commits bb8cf1f and a394d82, outside the stage work that built the rest.
