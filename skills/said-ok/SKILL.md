---
name: said-ok
description: Use before relying on exit code 0 from a shell command that downloads, writes files, runs a pipe or loop, dumps or loads a database, or runs tests. Looks the command up in tested data (Said OK) and gives the check that catches a false OK.
---

# Said OK: is exit 0 enough?

Some commands end with 0 ("OK") although the job was not done. Said OK tested this with real faults and keeps the results as data.

## When to use

Before you treat a command's exit code 0 as proof that it worked, when the command:

- downloads with `curl` or `wget` and saves or pipes the result,
- has a pipe (`a | b > file`), a `for` or `while` loop, `;`, or `find -exec ... \;`,
- loads or dumps a database (`psql -f`, `mysql`, `sqlite3`, `pg_dump | gzip`),
- runs tests (`go test`, `cargo test NAME`, `node --test`),
- writes a lot of output on a disk that may be full.

## How

Ask the MCP tool `check_command` with the exact command line, or run:

```bash
node "${CLAUDE_PLUGIN_ROOT}/bin/said-ok.mjs" "THE COMMAND"
```

The answer says whether the command was tested, when it said 0 although it failed, and a check that was tested both ways (it caught every faulty run and had no false alarm in good runs).

## Rules

- "not tested" means not tested. Do not read it as safe or unsafe.
- Prefer the tested check, for example `set -o pipefail`, `curl -f`, `psql -v ON_ERROR_STOP=1`.
- When the check is not possible, look at the result itself: the file's size and content, the rows in the table, the number of tests that ran.
