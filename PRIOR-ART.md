# Prior art

Before building anything, we searched for people who already did this. This file lists what we found, what each one does well, and what it does not do. Searched on 2026-12-23 with web search, and by reading the projects themselves where we could.

**Short answer:** many people have written that "exit 0 is not proof the work happened". Some have listed a handful of examples. Researchers have shown, with fault injection, that programs often ignore errors. We found nobody who breaks the environment on purpose (full disk, cut connection, a failing system call) for hundreds of everyday commands, checks the result with a separate program, repeats it, keeps the proof, tests a fix, and publishes the answers as data that a person or an AI agent can look up. That is the missing part, and it is what Said OK does.

## Lists of commands that "succeed" when they did not

| What | What it does well | What it lacks |
| --- | --- | --- |
| [VantixOps/silent-failures](https://github.com/VantixOps/silent-failures) (Sep 2026, MIT) | 11 shell and Linux pitfalls, each a small script that proves the behaviour. GitHub Actions re-runs them on every push. Good rule: "a zero needs a positive control". | Mostly shell rules (`set -e`, `if` without `else`, `pipe \| tail`, `systemctl show`). No broken environment, no fault injection, no repeats, no data file, no lookup tool, no agent tools. 11 entries. |
| [lifehacker.dev: "Exit 0 is not success"](https://lifehacker.dev/posts/2026/10/21/exit-0-is-not-success/) (Oct 2026) | 9 commands with a real failure and exit 0: `curl` saving a 404 page, `find -exec \;`, `jq` and `yq` printing `null` for a missing key, `git stash` with nothing to save, `node --test` running 0 tests, `sed -i` with a pattern that does not match, `cp -n` skipping. Uses a local server. Ran `curl` 1,000 times. | The article says itself that most rows are single runs. Several rows are "the tool did what it is documented to do, and the user's input was wrong" (a typo in a key). No injected faults, no data, no tool to look things up. |
| [Stack Overflow blog: "a green exit code is not evidence that the work happened"](https://stackoverflow.blog/2026/10/08/a-green-exit-code-is-not-evidence-that-the-work-happened/) (Oct 2026) | Argues well that agents should check the work, not the exit status. | About agents, not commands. Names no tested commands. |
| [CLI Agent Spec](https://cli-agent-spec.github.io/challenges/04-critical-output-and-parsing/01-critical-exit-codes/) | A specification for people who *build* tools that agents call: how exit codes should look. | A rulebook for future tools. The exit-code page does not test any existing command. |
| [BashFAQ/105](https://mywiki.wooledge.org/BashFAQ/105): why `set -e` does not do what you expect | The classic explanation of the holes in `set -e`. | Explanation, not measurement. Shell only. |
| Many blog posts ("my agent said it succeeded", "silent success trap") found by search | Real stories. | Single anecdotes, no shared method or data. |

## Research on programs that ignore errors

| What | Finding | Why it is not Said OK |
| --- | --- | --- |
| Gunawi et al., [EIO: Error Handling is Occasionally Correct](https://www.usenix.org/legacy/event/fast08/tech/full_papers/gunawi/gunawi.pdf), FAST 2008 | Static analysis of Linux file systems and storage drivers: about 13% of error paths drop the error, and write-type calls drop errors far more often (about 19.6%) than read-type calls (about 4.3%). | Studies the kernel, not the commands people type. |
| Yuan et al., [Simple Testing Can Prevent Most Critical Failures](https://files.usenix.org/s3fs-public/cdn/osdi14-paper-yuan.pdf), OSDI 2014 | 92% of catastrophic failures in the studied distributed systems came from wrong handling of errors that the software had already signalled. | Distributed systems in Java, studied from bug reports. Not command-line tools. |
| van der Kouwe, Giuffrida, Tanenbaum, [On the Soundness of Silence: Investigating Silent Failures Using Fault Injection Experiments](https://www.cs.vu.nl/~ast/Publications/Papers/edcc-2014.pdf), EDCC 2014 | The closest research. Injected faults into programs (bzip2, gzip, xz, od, sort, bash, vim, Apache, nginx) and found that on average 13.8% of activated faults gave a "silent failure": different output, but a normal exit status. | Injects bugs into the program's own code (changed branches, wrong pointers). We break the *environment* the program runs in, which is what happens in real life to an unchanged program. It is a research paper, not a lookup for users. |
| Jiang et al., [FIFUZZ: Fuzzing Error Handling Code using Context-Sensitive Software Fault Injection](https://www.usenix.org/conference/usenixsecurity20/presentation/jiang), USENIX Security 2020 | Fails library calls in different calling contexts to reach error paths. Found 50 unique bugs in 9 C programs, 32 confirmed. | A tool for finding security bugs (we read the summary, which speaks of security problems, not exit codes). No public table of "this command says 0 when it failed". |

## Fault injection tools (the "how", not the "what")

| What | Notes |
| --- | --- |
| [strace `--inject`](https://man7.org/linux/man-pages/man1/strace.1.html), introduced in strace 4.15 ([talk by Dmitry Levin, FOSDEM 2017](https://archive.fosdem.org/2017/schedule/event/failing_strace/attachments/slides/1630/export/events/attachments/failing_strace/slides/1630/strace_fosdem2017_ta_slides.pdf)) | Fails the Nth call of a chosen system call with a chosen error. Works even for programs that do not use the C library in the usual way (Go, static binaries). Said OK uses this. |
| [libfiu / fiu-run](https://blitiri.com.ar/p/libfiu/doc/posix.html) | Fails POSIX library functions through `LD_PRELOAD`. Misses programs that make system calls directly. |
| [roy2220/stracetest](https://github.com/roy2220/stracetest) | A Go test helper that runs subtests under strace with injected faults. For testing your own Go code. |

None of these publish results for other people's tools. They are the drill, not the map.

## The makers already care about this

- GNU coreutils has a test, `tests/misc/io-errors.sh`, that writes to `/dev/full` and expects failure. We could not read the file during this search (the Debian sources site showed a browser check), so we do not claim what it covers. It tells us the GNU tools are tested for this, which matches the early hint that `cp`, `sort` and `gzip` are honest.
- A [2018 musl mailing list thread](https://openwall.com/lists/musl/2018/08/02/3): `ls` writing to `/dev/full` exited 0 on Alpine. The musl maintainer traced it to BusyBox `ls`, not to musl, and GNU `ls` built with musl was honest. This is a strong hint that Alpine (BusyBox) answers can differ from Debian (GNU), so Said OK tests both.

## Our neighbours

The user's other projects, which we read for style and do not repeat:

- [Halfway](https://github.com/NavjotSingh-ca/halfway): what a *killed* command leaves behind, and whether running it again repairs it. Said OK never kills the command. It looks at one run that ends by itself and says 0.
- [Real Limits](https://github.com/NavjotSingh-ca/real-limits): the default limits software really has.
- [homebound](https://github.com/NavjotSingh-ca/homebound): keeps an agent inside its project folder.

## What Said OK adds

1. **Broken environment, unchanged program.** Full disk, `/dev/full`, a failing `write` or `fsync`, a server that cuts the connection, a step in a pipe that fails. These happen to everyone.
2. **The systematic sweep.** For each command, fail every important system call in turn and record which file or connection it was about. We found no published sweep like this for everyday commands.
3. **Rules that make each result believable**, enforced by the test program: a good run first, a checker that is shown to say no, proof that the fault happened, the exit code taken from the process itself, repeats, exact versions, not as root.
4. **The cure is tested too**: a short check that catches the lie in every lying run and stays quiet in every good run.
5. **Honest results are published too.** "Tested, honest" is useful.
6. **Lookup for people and agents**: data file, command line tool, MCP server, Claude Code hook, a site.

If you know of work we missed, please open an issue. We will add it here, and change our plan if it already does part of this.
