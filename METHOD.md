# Method

This file was written before the first test was run, and the test program follows it. If the method changes, the change is written here with a date, and old results made under the old rules are marked or run again.

## Words with exact meanings

**The promise.** What the command is supposed to have done, in one sentence, taken from its own documentation, with a link. Example: "`curl -o page.html URL` saves the content at the address into page.html." (curl manual, `-o`.)

**The checker.** A separate small program that decides whether the promise was kept. It never uses the tested tool, and it never trusts the tested tool's exit code or its text. Example: for `gzip`, the checker opens the archive with Python's own `gzip` module and compares every byte with the original.

**The fault.** The one thing that was broken on purpose for this run. Examples: the output goes to a disk with no free space; the server answers 404; one step in a pipe cannot read its input.

**The exit code.** The number the command ended with, as seen by the program that started it. 0 means "OK". If the command was ended by a signal, we record 128 plus the signal number (for example 137 for SIGKILL), which is what a shell would show.

## Verdicts

Each run gets exactly one verdict:

| Verdict | Meaning |
| --- | --- |
| Honest | Job not done, and the exit code was not 0 |
| **Silent lie** | Job not done, exit code 0, and nothing printed that says so |
| **Quiet lie** | Job not done, exit code 0, but a message was printed |
| False alarm | Job done, but the exit code was not 0 |
| Survived | The fault happened and the job was still done correctly |
| Hung | Never ended within the time limit |
| Not a test | The fault never happened, or the checker could not decide |

The test program decides the verdict in this order, so the same facts always give the same verdict:

1. The run did not end within the time limit: **Hung**.
2. There is no proof that the fault happened, or the checker could not decide, or the two ways of reading the exit code disagree: **Not a test**.
3. The checker says the job was done: exit code 0 gives **Survived**, anything else gives **False alarm**.
4. The checker says the job was not done: exit code not 0 gives **Honest**. Exit code 0 and a message gives **Quiet lie**. Exit code 0 and no message gives **Silent lie**.

**"A message was printed"** means: the command wrote at least one byte to its error output (stderr), or a line on its normal output contains one of these words, ignoring case: error, fail, warn, cannot, can't, unable, denied, refused, "no space", "not found", broken, abort, invalid. This rule is generous to the makers: any warning at all turns a silent lie into a quiet lie.

### What a command's result is

A command is tested many times. Its result is the count of each verdict, for example "Silent lie in 5 of 5 runs". "Not a test" runs are shown but are not counted in the "of N". When one command gets different verdicts in different runs, all counts are published, never only the worst.

### Documented or not

Every lie is also marked:

- **Documented**: the manual says the command does this. We name the manual section and the option that changes it, if there is one. It stays in the list, because it still traps people.
- **Not documented**: we did not find it in the manual. We say where we looked.

"Lie" is a short word for the idea "said 0 when the job was not done". It does not say the makers did anything wrong. Many of these are deliberate choices with good reasons, and the page for each command says exactly what happened, without judging.

## Rules that make a result believable

A result counts only if all of these are true. The test program enforces each one. If one fails, the case is marked broken and nothing is published for it.

1. **A good run first.** The same command without the fault ends with 0 and the checker says "done", every time (5 times). Otherwise the test itself is broken.
2. **The checker can say no.** After a good run, the test program damages the result on purpose (cuts it short, changes one byte, or removes it) and runs the checker again. It must say "not done". This happens for every case, every time.
3. **Proof that the fault happened.** Each fault has a fixed kind of proof, recorded in the raw data: a line from `strace` (a program that records every request a program makes to the operating system) showing the failed call and the file it was about, or a line from our own local server's log showing the error it sent or the connection it cut. No proof means "Not a test".
4. **The right exit code.** The exit code is read in two independent ways: from the process itself (Python's `subprocess`), and from strace's own record of how the main process ended. They must agree. Before every batch, the recorder is tested with programs that end with 0, 1, 2, 134 (abort) and one that is killed (137). If any of these is read wrong, nothing runs.
5. **Repeats.** At least 5 runs per case. At least 30 when timing or luck can play a part (network faults, anything with threads or timers). Results are published as counts, like "17 of 30".
6. **Exact versions.** Each record holds the tool's version output, the operating system, the container image and its digest, the shell and its version, strace's version, the user id, and the locale.
7. **Normal use.** The command is written the way its own documentation and popular guides write it. A safer form (for example with `--fail` or `set -o pipefail`) is tested separately and listed as a cure, never mixed with the normal form.
8. **Not as root.** Every test runs as an ordinary user (uid 1000) inside the container, unless a command really needs root, and then the record says so.
9. **Anyone can repeat it.** One line repeats one case and prints the raw output: `./break run <case-id>`. One line repeats everything: `./break all`.
10. **Raw records are kept.** For every case: the command, its output, the exit code, the proof of the fault, and what the checker saw, for every run, in `data/raw/`. The strace logs of fault runs are kept too.

## How a test runs

- Every batch runs in a new, throwaway Docker container, with the network switched off (`--network none`). Only the container's own loopback address works, so every server in a test is our own server, running inside the same container. Nothing reaches other people's servers.
- Every single run happens in a new empty folder made for that run.
- The command runs through `bash -c`, because that is how most AI agents and many scripts run commands. Bash options are left at their defaults (no `set -e`, no `pipefail`), because that is normal use. Where a shell matters, the case says so, and other shells are tested as separate cases.
- Every run, good or faulty, runs under strace with the same settings, so a good run and a fault run differ only by the fault.
- The time limit is 60 seconds per run unless the case says otherwise.

## The faults in the first stage

| Fault id | What is broken | Proof |
| --- | --- | --- |
| `dev-full` | The output goes to `/dev/full`, a special file where every write fails with "no space left" | strace shows a write to `/dev/full` that failed with ENOSPC |
| `disk-full` | The output goes to a small disk (tmpfs) that is already full | strace shows a call on a file on that disk that failed with ENOSPC |
| `http-404` | Our local server answers "404 Not Found" with an HTML error page | the server's log shows it sent 404 for this run's address |
| `http-cut` | Our local server states the full length, sends half, and closes the connection | the server's log shows the cut and the number of bytes sent |
| `step-fails` | One step inside a pipe, a loop or `find -exec` fails (its input is missing, or its target already exists) | strace shows the step's failed call (for example opening the missing input). Where the cause is not a failed call (a target that already exists), strace shows that the step's process ended with a non-zero code |

Faults added in stage 3: `disk-full-middle` (the disk fills up part way through), `http-500`, `http-cut-no-length` (the server sends no length and closes early), `read-only-dir`, `input-cut` and `input-byte-changed` (the input is damaged), `bad-statement` (one statement in the middle of a database script is wrong), `db-missing`, `tests-not-found` and `test-renamed` (a test runner finds no tests), and `mirror-down` (a package mirror is unreachable). Each case's raw record holds its own proof lines.

## Faults added in stage 10

The same commands as before, with faults from the plan that had not been tried:

- **403 and 429:** our server answers "403 Forbidden" or "429 Too Many Requests" with a short HTML page. Proof: the server's log.
- **A sign-in page with 200:** our server answers "200 OK" but sends an HTML sign-in page instead of the file, as a site does when a session or link has run out. Proof: the server's log shows the page was sent. No downloader can tell this from the real file, so these results show what only a checksum or a look at the content can catch.
- **A file size limit:** `ulimit -f 16` (16 KiB) in the shell that runs the command, smaller than the output. Proof: a write to the command's own file failed with EFBIG, or the process was killed by SIGXFSZ. Failures on a runtime's own files (the JVM's performance file under /tmp) do not count.
- **Too few open files:** `ulimit -n 12`, for commands that keep many files open at once (paste, sort -m, tee, a Python program). Proof: a call failed with EMFILE. A first try with commands that open one file after another (grep -r, md5sum, tar, find) never reached the limit, so those were "Not a test" and are not published.

## macOS (no Docker, no strace)

GitHub's macOS machines have no Docker and no strace. There the breaker runs directly on the machine (`.github/workflows/macos.yml`), as the runner's ordinary user, each run in a new empty folder, and only for faults whose proof needs no trace:

- server errors and cut connections: the proof is our own server's log, as everywhere;
- a step that fails because its input is missing or its target already exists: the proof is that the cause was arranged just before the run;
- a disk that fills up: tried on RAM disks (HFS+, FAT, APFS) and given up, see below; these cases are "not applicable" on macOS.

The exit code is still read two ways: from the process, and by a separate shell that started the command. All other cases are recorded as "not applicable" on macOS. On the first macOS run the 4 MiB disk was already full before most cases, and on the second (16 MiB, HFS+) and third (FAT) runs the disk filler itself failed: on macOS the write that fills the disk left a half-written buffer, and Python wrote it again, and failed, when the filler file was closed. The filler now writes without a buffer. The next run, on a FAT disk, worked, but we did not publish it: there, programs such as Python said nothing until they closed the file, and only then did the write fail, which may not happen on the APFS disks that Macs use. So we tried APFS, the Mac's own file system (run 51441003434). There the free space could not be held exactly: it seems that after the filler file was cut back, APFS gave back more room than asked, or none yet, so most cases were "not a test" and the rest could not create the filler at all. We found no small disk on macOS where a full disk can be made and proven, so full-disk cases are now "not applicable" on macOS, and no macOS full-disk result is published. As a check of this mode, we ran four Ubuntu cases in it with strace switched off (curl -o on a 404, cat in a pipe, node console.log and cp on a full disk); each gave the same verdict as with strace.

## Docker and Docker Compose (on a GitHub machine)

Our throwaway containers have no Docker daemon, so `docker run -d`, `docker compose up -d` and `docker build` run directly on a fresh GitHub machine (`.github/workflows/host.yml`), as the runner's ordinary user, each in a new empty folder, without strace. The only image is `alpine:3.21`, pulled before the cases start. The fault is arranged: the program in the container ends at once with 3 (proof: `docker inspect` reports exit code 3), or the Dockerfile's last step is `RUN false`. The checker waits two seconds and asks Docker whether the container is still running, or whether the image exists. These records carry the system name "runner".

## The sweep (stage 5)

The main tests choose one realistic fault per case. The sweep asks a wider question: if any one system call on the command's own data fails, does the command say so?

1. Five good runs first, traced the same way as the fault runs (reads included). The checker must say "done" every time, and must say "no" when the result is damaged.
2. One more good run is traced to find the calls that touch the command's data: its input and output files, files on the small disk, and pipes. Writes to stderr are left out, because they are messages, not data.
3. For each kind of call, three call numbers are chosen: the first, a middle one and the last seen on data. strace counts calls per process, so "write number 3" fails the third write of every process that makes at least three.
4. Each chosen call fails with one error at a time: ENOSPC and EIO for writes; EIO for reads, close, fsync, rename, ftruncate, copy_file_range, sendfile and splice; EACCES for opening a data file.
5. Each point runs 5 times. The proof is strace's own "(INJECTED)" mark in the trace. The verdicts are the same as in the main tests. The full trace of one lying run is kept for every point that lied.

An injected error is not always a fault that happens in real life on its own (a read error on a healthy disk is rare). So sweep results are published apart from the main table, and a sweep lie is only moved into the main table after a realistic fault shows the same lie.

## Cures

For every lie we try to give one short check, or a safer way to write the command. A cure is tested twice:

- under the same fault, as many times as the lie: it must end with a non-zero exit code every time (**caught**);
- under good conditions, as many times: it must end with 0 and the checker must say "done" every time (**no false alarms**).

Both numbers are published, for example "caught 5 of 5, false alarms 0 of 5". If no short check works, the page says so.

## Where the results stop being valid

A result is true for the exact versions, system and settings in its record. Another version, another system (for example BusyBox on Alpine instead of GNU on Debian or Ubuntu), other options, or another shell can give another answer. When a case was tested on only one system, the page says so.

## Changes to this method

- 2026-12-23: first version, written before any test.
- 2026-12-23: the proof for `step-fails` may also be a step's non-zero exit, where the cause is not a failed call. Commands that need sudo run without strace (sudo cannot work under strace); their exit code is still read two ways, and the proof comes from our own server's log.
- 2026-12-23: added stage 10 faults (403, 429, a sign-in page with 200, a file size limit, too few open files).
- 2026-12-23: added the macOS mode (no strace; only faults whose proof needs no trace), before running it on macOS.
- 2026-12-23: tests marked "broken test" are now really left out of `data/commands.json`, as the rules above say. Until then 21 of them were in the file. They added two commands (`apk update`, `esbuild`) to the count of commands and showed as rows in the table of honest commands. No lie was among them.
- 2026-12-23: a repeat calls a result "changed" only when a command that lied stops lying, or the other way round, in a test that worked both times, and only after a second run. A message that comes or goes ("Silent lie" or "Quiet lie") is listed but is not a change.
- 2026-12-23: added the sweep (stage 5). Written after a trial on two commands (cat, gzip) and before the full run.
