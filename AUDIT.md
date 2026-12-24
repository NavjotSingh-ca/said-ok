# Audit: where Said OK could be wrong

We tried to break our own work the way a careful critic would. Each point says what could be wrong, how much it matters, and what we did about it. Points marked **open** are not fixed yet.

## 1. The test can change what it measures

**strace.** Every traced run goes through strace, which slows each system call and stops the program at each one. A program that behaves differently when slow, or that checks for a tracer, could give another result.
What we did: good runs and fault runs use the same trace settings, so they differ only by the fault. We also repeat some lies with no strace and no breaker code at all, in a plain container: `tools/confirm_without_strace.sh`. On 2026-12-23 it gave exit 0 for openssl dgst, Miller, xmllint, Lua, R, BusyBox awk and BusyBox grep writing to `/dev/full`, and exit 1 for GNU cat, the same as the traced runs. **Open:** only 7 commands are confirmed this way so far.

**/dev/full is not a real disk.** Every write to `/dev/full` fails at once. A real full disk can accept part of a write, and some file systems (ext4 with delayed allocation, network file systems) report the error only at `close` or `fsync`. What we did: most commands are also tested on a small disk (tmpfs) that fills up part way through. On 2026-12-23 we also repeated 40 commands on a real, nearly full ext4 disk, with a separate script and without strace (`tools/real_disk.py`, results in `data/real-disk.json`): the 10 lies lied and the 30 honest commands were honest, 5 of 5 times each. **Open:** no test on XFS, NFS or a quota; tmpfs and ext4 report ENOSPC at write time, which is the easy case for a program. A program that ignores errors from `close` would pass our disk tests and could still lose data on a real disk.

**Containers.** Tests run in Docker on one Linux kernel (the build machine's, or GitHub's). The kernel is shared. Windows and other kernels are not tested. macOS is tested only for the faults whose proof needs no strace (server errors, cut connections, a step that fails because its input is missing), and only on GitHub's macOS machines, without a container. A full disk is not tested there (METHOD.md says why).

**Our own machine.** A lie could come from something odd on the build machine. To check, we picked 20 lies at random, wrote the seed down first, and ran them again from zero on GitHub's machines (fresh clone, images built again). All 20 still lied (`data/from-zero`).

## 2. The checker could be wrong

**A checker that uses the tested tool.** The rule is that the checker never uses the tested program. Most checkers compute the expected result in Python. For a few stage 6 commands where the exact output is hard to compute (git log, ls -l, du, stat, pr, numfmt, fmt, tar -t, unzip -p, diff, and in the last batch shuf, xxd -p, hexdump, strings, file, column, GNU parallel, uname, id, grep -l and ls -R), the expected output is made by the same command in a separate folder with no fault, just before each run. So for these the checker answers "is the output whole?", not "is it right?". The record says so in its notes ("expected output made by the same command with no fault"). This is weaker, but enough for the question we ask: did the command say OK although its output is cut off?

**The checker can say no.** After every good run we damage the result (cut a file in half, change a byte, remove a file) and check that the checker notices. A case whose checker fails this is marked "broken test" and is not published.

## 3. How we count can flatter the result

**"Commands" counts forms, not programs.** `sort -n` and `sort -u` count as two commands, because a program can check errors on one code path and not another. This makes the number of commands larger than the number of programs. `data/commands.json` gives both (`commands` and `tools` in its summary). Any headline should say which one it uses.

**5 runs is not a rate.** "Said 0 in 5 of 5 runs" means the command lied every time we tried, not that it always lies. For faults where timing matters (a cut connection) we use 30 runs.

**Choice of commands.** The list in `suspects.md` is a judgement, and some commands are on it because we suspected them. So the share of lying commands says nothing about commands in general.

**The message rule is generous to makers.** A run counts as a "quiet lie" (it said 0 but printed a warning) when it printed anything to stderr, or a line with a word like "error" or "fail" to stdout. So `node --test` with no tests prints "# fail 0" and counts as a quiet lie, not a silent one. The rule was written before testing and we kept it, but this one result reads oddly.

## 4. Versions

Results are for the versions that Ubuntu 24.04, Debian 12, Alpine 3.21 and macOS 26 ship, which are often older than the newest release. ffmpeg shows why this matters: 5.1 on Debian lies on a full disk, 6.1 on Ubuntu and Alpine does not. A maker may already have fixed a lie. The draft reports in `drafts/` say this and ask for a check on the newest release before anything is sent.

## 5. "Documented or not"

For each lie we looked for the behaviour in the tool's own manual and quote it in `data/notes.json`. Some of this reading was done by an AI helper. **Open:** a person has not checked every quote and link yet. Several manuals say the opposite of what the tool did (xmllint, xsltproc, pdftotext, qpdf, Miller, SoX promise a non-zero exit on output errors); those are marked "not documented".

## 6. "Normal use" labels

The site shows each command the way a person would write it, for example `lua app.lua > out.txt`. For some languages the test actually runs the same code with `-e` or from a file the breaker writes. The real command is in each record (`command`), next to the label (`label`).

## 7. Raw records edited after the run

Some raw records were edited after their runs, for metadata only: the xsltproc and GraphicsMagick records got an https link to the manual instead of an http one, one case was renamed to fit the id pattern (`redirect--read-only-dir`), and three were renamed because their ids differed only by capital letters, which breaks on macOS and Windows file systems (`curl-O` became `curl-remote-name`, `tar-cJf` and `tar-cjf` became `tar-cf-xz` and `tar-cf-bzip2`). On the first macOS run the clash cost one record: the `curl -s -o` 404 record was overwritten by the `curl -sO` one, so it has to run there again. No record was lost on Linux. A test now fails if two ids differ only by case. Each has an `edited_after_run` field that says what changed. No result was changed.

## 8. The sweep is harsher than real life

The stage 5 sweep fails one system call at a time with `strace --inject`. A read error on a healthy disk is rare, and strace counts calls per process, so "write number 3" fails the third write of every process. These results are kept apart from the main table and are not counted in the headline numbers.

## 9. The lookup tool and the hook

**The hook rate is measured on tldr-pages examples**, which are written by people for people. Commands that AI agents run may make the hook speak more often. **Open:** measure it on real agent transcripts, if any public ones can be used.

**A bug we found:** the rules had two `case "go":` labels, so the rule for `go test` with no test files could never run. A new test now fails if any program has two labels.

**The lookup compares forms, not runs.** It says a result counts when the program, the job, the options and the kind of output are the same as in a test. A list in `bin/forms.mjs` says which options are harmless (`-v`, `-q`, a host name, a compression level). That list is our judgement. For general shell traps (a pipe, a loop, `;`, `$( )`) it shows the result of one tested example for every line with the same shape, because the shell, not the program, decides the exit code there.

## 10. Security tools

The plan says: if a security tool says "verified" when it was not, do not publish it; tell the owner and draft a report. `tools/build_data.py` holds back any lie in the security family. On Ubuntu, Debian and Alpine, every security check we tested (sha256sum -c, md5sum -c, gpg --verify, openssl dgst -verify, ssh-keygen -Y verify) refused a changed file and ended with an error.

## 11. Lies with no tested check

Every published lie now has a check that we tested both ways, except for two commands:

- `tsc --outDir dist` on a full disk: `node --check` on the output did not help (0 of 5), because the cut file was still valid JavaScript, only shorter. A fix needs a change to the program, not to the command line.
- `kubectl apply` when the program in the container dies at once: `kubectl rollout status` right after it also ended with 0 (0 of 5), because the container counted as running for a moment before it died.

(`make` with a pipe on macOS now has one: GNU make 3.81 there has no `.SHELLFLAGS`, but `make SHELL='/bin/bash -o pipefail'` caught it 5 of 5.)

Some checks only work with something the command itself cannot know. A download cut short, when the server never said how long the file was, is caught only by comparing with the publisher's SHA-256 checksum (30 of 30), so it works only where the publisher gives one. A sign-in page saved in place of the file is caught by looking at the file's first bytes for a web page, which assumes the file you wanted is not a web page itself.

## 12. The site

We looked at the site in a real browser on GitHub's machines (`.github/workflows/site-check.yml`, served from the machine itself): at phone and desktop width it does not scroll sideways, the search finds pg_dump, every keyboard stop we checked shows a focus outline, the page loads nothing from outside, and axe-core found no WCAG 2 A or AA problems. On 2026-12-23 we looked again in Chrome at 390 and 1280 pixels and found two faults that the check had missed: an opened entry with a long command made the page scroll sideways, and on a phone the table of honest commands put its results off the screen. Both are fixed. The search box now gives the same answer as the command line tool. The page has one colour scheme, also when the system is set to dark. **Open:** no test with a screen reader by a person.

## 13. Second attack, on the stage 10 entries (2026-12-23)

**The fault hit the wrong thing once.** For `soffice --convert-to` with a read-only output folder, the first proof was a refused write to LibreOffice's own file in `/usr/lib/libreoffice`, not to the output folder. LibreOffice's error message did name the output folder, but the proof must not lean on the program's own words. That case now needs a refused call on the output folder itself, and it was run again (it still lies). We then read the proof of every published lie with a read-only folder, a file size limit or an open files limit: each names a file in the run's own folder.

**The lookup mixed up two forms.** `docker run -d --name web nginx` got the result for `docker compose up -d`. Docker's forms are now told apart (`run -d`, `run`, `compose up -d`, `compose up`, `build`), and a test checks it.

**The macOS full-disk cases broke three times**, and none was published. The last cause was ours: the code that fills the disk left a half-written buffer, which Python wrote again, and failed on, when the file was closed. See METHOD.md.

**A result that the file system may have made.** The first macOS full-disk run that worked used a FAT disk. 23 commands said 0 there, many of them macOS's own tools (seq, tail, rev, column, fmt). But Python, which is honest on Linux, also said 0, and its message came only when the file was closed. That points to FAT on macOS failing writes late. We held all 23 back and ran the cases again on APFS, where the free space could not be held exactly, so no case there was a test. No macOS full-disk result is published.

**Test keys in the raw records.** A secret scanner finds "BEGIN OPENSSH PRIVATE KEY" in three `ssh-keygen -f` records. Those lines are the first 64 bytes of a write that failed, copied by strace: the fixed header of the key file format, made in a throwaway container, with no key material. We left them, because they are part of the proof. No other key, token or password is in the files or the git history; the only email addresses are GitHub's no-reply addresses and made-up `example.invalid` ones. One path from the build machine (`/home/claude/said-ok/bin/said-ok.mjs`) is in `tools/agent_trial/README.md`, because it is the exact text the agents in stage 8 were given.

**20 results marked honest, attacked harder.** We chose 20 honest Ubuntu results at random (seed 20261223, from those not yet in the sweep, leaving out downloads and security checks) and ran the sweep on each: every single system call on the command's data was made to fail, one at a time. 14 stayed honest at every point. 6 said 0 at some point:

- a C++ program that prints with `std::cout`: honest when the file size limit stops it, but a failed write with "no space left on device" or "input/output error" ends with 0 (6 of 8 points);
- a Haskell program that prints with `printf`: honest on a full disk, but one failed write near the end ends with 0;
- `zip` to standard output and `xxd -r -p`: a failed read of the input ends with 0; so does `/bin/echo $(seq 30000)` when the shell's read of seq's output fails;
- `git diff`: one refused open ended with 0 in 3 of 5 runs.

So "honest" holds only under the faults we name; these are now in the sweep table in the README. The main tables did not change, because their fault is the realistic one.

**The best defence of ten of the worst lies:**

1. `docker run -d` and `docker compose up -d`: "Detached means it does not wait." Right. Both are marked documented, and the check (`--wait`, or asking Docker a moment later) is given.
2. `go test ./...`, `cargo test -q parse`, `node --test` with no tests: "Running zero tests is not a failure, and we print it." The count is printed, so the entries say so. But a script that runs tests to decide whether to deploy reads 0 as "tests passed". We keep them.
3. `mysql --force`: "You asked it to go on after errors." Partly right: `--force` asks to continue. The docs do not say it should then end with 0, so it stays "not documented", and the entry says that the error is printed.
4. `psql -f` with a bad statement: "ON_ERROR_STOP is off by default, and the docs say so." Right; marked documented.
5. `./app > out.txt` for C, C++, Fortran and Nim: "The program must check for write errors, not the language." Right. The entries describe the program ("a C program that prints with printf and returns 0"), not the compiler.
6. `curl -s -o` on a connection cut with no length sent: "curl cannot know the file is short." Right; the entry says no short check exists, and only a checksum catches it.
7. `soffice --convert-to`: "It printed Error." True, and the entry is a quiet lie, which says so. It still ends with 0 and writes no PDF, so a script goes on.
8. `tesseract` on a full disk: we found no defence. The write failed with "no space left on device" and tesseract ended with 0.
9. `redis-cli < commands.txt`: "Without -e, errors are replies, not failures." Right, and documented; but `-e` did not help when commands come from a file (0 of 5 caught). We keep it.
10. `openssl dgst > out.txt` on a full output: we found no defence. OpenSSL is a security tool, but this is the digest output failing to be written, not a check saying "verified", so it is published.

## What would change our mind

- A lie that does not repeat on the newest release of the tool: we would mark it "fixed in version X".
- A lie that strace causes: the plain repeat would end with an error. So far none.
- A checker that is wrong: a good run that fails, or a damaged result that passes. Both stop a case from being published.

## A second check by another Claude (2026-12-23)

The Claude that looks after the owner's other projects tried to prove this project wrong, with its own scripts. It is the same model family as the builder, so this is a second look and not an independent review by a person.

**The results held.** 40 of 40 commands gave the same answer on a real ext4 disk, without strace and without the breaker (`tools/real_disk.py`).

**The lookup had real faults, now fixed:**

- It showed results for another form of a command. `unzip a.zip` got the warning for `unzip -p`, `openssl version` got the one for `openssl dgst`, and `wget -q URL` got one about unpacking with tar. A result now counts only for the same form. Otherwise the answer is "not tested in this form", with what was tested.
- It called one published lie honest: `gzip -c data.txt > data.txt.gz & wait` was answered with "ended with an error as it should". It also did not know some others, such as `seq ... | factor > out.txt`. A test now looks up every published lie by its own command and fails if one is missed.

## 14. Last round before the project was left alone (2026-12-23)

Done by another Claude, again the same model family.

**The data held results of broken tests.** METHOD.md says nothing is published for a broken test, but 21 were in `data/commands.json`. README counted `apk update` and `esbuild` as tested commands and showed broken tests in the table of honest ones. They are out now. No lie was among them.

**Two false alarms from our own repeat.** Issue 1 (Alpine, three tests with too few open files) said a result had changed. It had not: the earlier test had not worked there (its proof did not know how BusyBox opens files), and the fixed test gave the first real result, honest. Issue 2 (Debian, Tesseract) said a "Quiet lie" became a "Silent lie". Tesseract said 0 with lost text both times. The first test picture made it print a line about the resolution, in good runs too, and we had changed the picture. The comparison now ignores both kinds.

**The lookup made wrong claims.** We gave it about 3,700 snippets from the CI files, scripts and docs of 15 public projects and 3,250 examples from tldr-pages, checked by a program for crashes and hangs, and read the answers for about 170 of the first, 130 of the second and 329 lines of our own. Examples of what was wrong:

- `curl -sSL URL | sh` "can say OK when it failed", although our own tests found it honest on a 404 page;
- `set -e; cp a b; echo done` was called a trap, although `set -e` stops there;
- `bash -o pipefail -c 'a | b'` was called a trap;
- `curl --fail-early` and `curl -ofile` counted as `--fail`;
- the text of a here-document was read as commands;
- `python3 manage.py migrate` was called honest, because a small test program of ours was;
- `docker compose up -d --wait` was warned about, although `--wait` is the tested check.

The 329 lines are now a test (`tests/real-lines.json`), and another test fails if a command that was honest in every test is said to lie.

**The checks were tried by hand.** 40 checks for the most used commands were run on one Ubuntu 24.04 machine, with our own scripts and without the breaker: each caught the fault and stayed quiet on a good run. Three have gaps, and the data now says so (`check_note`): looking for `ERR` in redis-cli's replies misses `WRONGTYPE`; Node 24 and newer print other text for `node --test`; and `| cat` without `set -o pipefail` hides a failure of the command itself. For `find -exec ... \;` the lookup offers the `+` form only when `{}` is the last word.

**Not checked in this round:** the changed workflows have not run on GitHub yet, and the Alpine image was not built again after the apk parts were taken out.
