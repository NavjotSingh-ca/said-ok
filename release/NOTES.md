Said OK 0.1.0: which commands end with 0 ("OK") when the job was not done.

We broke <!--n:commands-->316<!--/--> commands (<!--n:tools-->181<!--/--> programs, some written several ways) on <!--n:systems-->Alpine Linux v3.21, Debian GNU/Linux 12 (bookworm), Ubuntu 24.04.5 LTS, macOS 26.7.3<!--/--> on purpose, with full disks, closed outputs, server errors, cut downloads and failing steps: <!--n:runs-->8,845<!--/--> runs with faults, each repeated at least 5 times. <!--n:lying_commands-->89<!--/--> commands ended with 0 at least once when the job was not done. For <!--n:lying_commands_cured-->81<!--/--> of them we found a short check that was tested both ways on a system where the command lied: it caught the fault and raised no false alarm on good runs. For the rest we have no tested check yet, and the data says so.

What is in this release:

- `data/commands.json` and `data/commands.csv`, with a schema (data under CC0)
- `npx said-ok "<command>"`: says whether a command line is known to say OK when it failed
- an MCP server (`said-ok mcp`) and a Claude Code plugin with a skill and a hook
- the breaker that made the data, with every raw record (code under MIT)

What was not tested: Windows; most commands on macOS; faults other than the ones listed in METHOD.md; any version other than the one written in each record. Five runs show that a command can lie, not how often it does.

Made by Navjot Singh and Claude (an AI). How we tested is in METHOD.md; what could be wrong with it is in AUDIT.md.
