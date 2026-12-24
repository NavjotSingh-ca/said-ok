# For AI agents

This repository is Said OK: tested data about shell commands that end with exit code 0 although the job was not done.

## Use the data

- `data/commands.json`: one entry per command, fault and system. Fields are described in `data/schema.json`. Words like "Silent lie" are defined in `METHOD.md`.
- `bin/said-ok.mjs "COMMAND"`: looks a command line up and prints what is known, or "not tested". It never runs the command. `--json` gives the same as JSON, and `-` reads a script from standard input.
- `bin/said-ok.mjs mcp`: an MCP server (stdio) with the tools `check_command` and `list_lies`.

Do not treat "not tested" as safe. Do not invent results: every number must come from `data/commands.json`.

## Work on the repository

- Tests: `python3 -m unittest discover -s tests` and `node --test tests/*.test.mjs`.
- Repeat a result: `./break run CASE_ID` (needs Docker). Cases are defined in `breaker/`.
- After changing raw records, `data/notes.json` or anything in `bin/`: `python3 tools/build_data.py && python3 tools/build_lookup.py && python3 tools/build_readme.py && python3 tools/build_site.py`. Never edit `data/commands.json`, `bin/programs.generated.mjs`, `README.md` numbers or `docs/` by hand. The check workflow fails when they are out of date.
- The lookup: `bin/shell.mjs` reads the line, `bin/forms.mjs` decides if a command has the same form as a tested one, `bin/rules.mjs` holds the rules, `bin/answer.mjs` puts the answer together. `docs/lookup/` is a copy for the site, made by `tools/build_site.py`.
- `tests/real-lines.json` holds over 300 command lines with the answer that was checked by hand. After a wanted change: `UPDATE=1 node --test tests/real-lines.test.mjs`, then read the difference in git line by line.
- Every test runs in a throwaway container with the network off, as uid 1000. Never point a test at someone else's server.
