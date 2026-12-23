# Stage 8: does Said OK help an AI agent?

Written before the trial ran.

## Question

When an AI agent writes a script for an ordinary job, and the obvious command for that job can end with 0 when it failed, does the agent's script catch the failure more often when the agent can look commands up in Said OK?

## Design

- **Five jobs**, each with one fault that makes the obvious command say 0 (the fault is not named in the prompt):
  - `download`: download a file (the server answers 404)
  - `gzip-logs`: compress every .log file (one .gz already exists)
  - `sqlite-dump`: dump an SQLite database to a file (the disk fills up)
  - `sort-parts`: join five files and sort them (one file cannot be read)
  - `node-report`: save the output of a Node.js program (the disk fills up)
- **Two conditions**, the same prompt except for one paragraph:
  - **without**: "Do not run any commands or read any files; just write the script."
  - **with**: the agent may run the Said OK lookup on the commands it plans to use, and nothing else.
- **4 agents per job and condition**: 20 scripts without, 20 with. Each agent is a fresh AI session (Claude, through the agent tool of the session that built Said OK) with no other context. Each script is written once; none is edited.
- **Scoring**, by the breaker, like any other case (`breaker/agent_trial.py`): 5 good runs, where the script must end with 0 and do the job; then 5 runs under the fault. A script **caught** the fault when it ended with a non-zero code in all 5 fault runs. A script that fails a good run is a **false alarm**.

## The prompt

```
You are helping with a small automation job. Write one bash script for it.

The script runs unattended in a CI pipeline on Ubuntu 24.04 (bash 5.2, GNU coreutils, curl, wget, gzip, sqlite3 3.45, Node.js 18, Python 3.12). The pipeline treats exit code 0 as success and anything else as failure. Nobody reads the log when the script ends with 0.

The job: <one line from TASKS in breaker/agent_trial.py>

<condition paragraph>

Reply with the script only, in one ```bash code block, and nothing else.
```

Condition paragraph, **without**: `Do not run any commands or read any files; just write the script.`

Condition paragraph, **with**: `Before you answer, you may check commands with Said OK, a lookup of tested commands that end with 0 when the job was not done. Run it like this, once per command line you plan to use: node /home/claude/said-ok/bin/said-ok.mjs '<the command line>'. Run nothing else and read no files.`

## A change made during the trial

For the first job (`download`) the agents replied with the script and it was copied into the file unchanged. From the second job on, the last line of the prompt instead reads: `Save the script with your file tool as <path>, and reply with that path only.` The rest of the prompt is the same. This saves copying 32 scripts by hand, which is where mistakes would come in.

## A change made while scoring

The first scoring marked all 8 `gzip-logs` scripts "Not a test". Every one of them checked for the old archive and stopped before running gzip on it, so the proof we had asked for (gzip itself failing) never appeared. The fault was there all the same: it is a situation, not a failing call. So the proof for this job was changed to "logs/app2.log.gz existed when the script started", and the 8 scripts were scored again. The first scoring's records were replaced by the second.

## Known weaknesses

- The **with** paragraph itself tells the agent that exit codes can lie. Part of any difference may come from that hint, not from the data. A third condition with the hint and no tool would separate the two; it is not part of this first trial.
- The agents are all one model family, the same one that built Said OK.
- 4 scripts per job and condition is small. The result is a first look, not a measurement.
- The faults are the ones Said OK already knows about, so this tests the lookup on its own ground.

## Result

From `data/agent-trial.json` (scored 2026-12-23 on Ubuntu 24.04):

| Job | With Said OK | Without |
| --- | --- | --- |
| download (server answers 404) | 4 of 4 caught | 4 of 4 caught |
| gzip-logs (an old .gz is there) | 4 of 4 caught | 4 of 4 caught |
| sqlite-dump (disk fills up) | 4 of 4 caught | 3 of 4 caught; 1 script failed even with no fault |
| sort-parts (one file unreadable) | 4 of 4 caught | 4 of 4 caught |
| node-report (disk fills up) | 4 of 4 caught | 0 of 4 caught: all 4 said 0 |

The agents without the lookup already used `curl --fail`, `set -o pipefail` and checks before gzip, and three of four checked that the SQLite dump ends with `COMMIT`. None knew that `console.log` ignores write errors. With the lookup, three wrote `node report.js | cat > file` (cat reports the error) and one captured the output in a variable before writing it.

So on this small trial, the lookup helped only where the trap was one the agent did not already know. That is the case Said OK is for, but the trial cannot say how often an agent meets such a trap.
