# Said OK

**A command ended with 0, which means "OK". Did the job really happen?**

Not always. When a server answers "404 Not Found", `curl -o file.txt URL` saves the error page as `file.txt`, prints nothing and says OK. When the disk is full, a Node.js program that prints with `console.log` loses its output, prints nothing and says OK.

We broke things on purpose (a full disk, a server error, a cut connection, one failing step in a pipe) and checked every result with a separate program. So far, <!--n:lying_commands-->6<!--/--> of <!--n:commands-->16<!--/--> commands said OK when the job was not done. The others were honest: they failed and said so. Tested on <!--n:systems-->Ubuntu 24.04.5 LTS<!--/-->, in <!--n:runs-->135<!--/--> runs with a fault.

This is an early version. More commands, more faults and more systems are coming. See [PROGRESS.md](PROGRESS.md).

## Commands that said OK when the job was not done

<!--table:lies-->
| Command | What broke | What happened | Said 0 | A check that works |
| --- | --- | --- | --- | --- |
| `curl -s -o file.txt URL` | Our local server answers 404 with a short HTML error page | The server answered 404 Not Found. | 5 of 5 runs | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 500 with a short HTML error page | The server answered 500 Internal Server Error. | 5 of 5 runs | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `node -e "for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')" > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Every write of the output failed with 'no space left on device'. | 5 of 5 runs | `check that the file is not empty`: caught 5 of 5, false alarms 0 of 5 |
| `node -e "for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')" > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | The disk filled up while Node was printing. | 5 of 5 runs | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `find logs -name '*.log' -exec gzip {} \;` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One gzip refused to overwrite logs/app2.log.gz, which already existed, and said so on stderr. | 5 of 5 runs | `end -exec with + instead of \;`: caught 5 of 5, false alarms 0 of 5 |
| `for f in logs/*.log; do gzip "$f"; done` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | The gzip for app2.log refused to overwrite logs/app2.log.gz and said so on stderr. | 5 of 5 runs | `set -e before the loop`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| gzip > data.txt.gz` | One step (cat) fails: its input file is missing | cat could not find data.txt and said so on stderr. | 5 of 5 runs | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| sort > sorted.txt` | One step (cat) fails: its input file is missing | cat could not find data.txt and said so on stderr. | 5 of 5 runs | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
<!--/table-->

"Said 0" counts the runs where the command ended with 0 although the checker found the job not done. <!--n:documented-->8<!--/--> of these <!--n:lying_cases-->8<!--/--> results are documented behaviour: the manual says it, and there is an option or a safer way to write the command. They are in this list because they still trap people and AI agents who trust the 0. Each command's record says where the manual says it.

A check "works" only if we tested it both ways: it caught the problem in every faulty run, and it stayed quiet in every good run.

## Commands that were honest

"Tested, honest" is a result too. These failed and said so with a non-zero exit code.

<!--table:honest-->
| Command | What broke | Result |
| --- | --- | --- |
| `printf 'line %06d the quick brown fox jumps over the lazy dog\n' $(seq 0 4999) > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Honest in 5 of 5 runs |
| `cp data.bin copy.bin` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `curl -s -o file.txt URL` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `curl -s -o file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Honest in 30 of 30 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `jq . data.json > pretty.json` | The output goes to /dev/full, where every write fails with 'no space left on device' | Honest in 5 of 5 runs |
| `python3 -c "for i in range(5000): print('line %06d the quick brown fox jumps over the lazy dog' % i)" > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Honest in 5 of 5 runs |
| `python3 -c "for i in range(5000): print('line %06d the quick brown fox jumps over the lazy dog' % i)" > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `sort data.txt -o sorted.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `tar -czf src.tar.gz src` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Honest in 5 of 5 runs |
| `wget -q -O file.txt URL` | Our local server answers 404 with a short HTML error page | Honest in 5 of 5 runs |
| `find logs -name '*.log' \| xargs gzip` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | Honest in 5 of 5 runs |
<!--/table-->

## How it is tested

Every result follows the rules in [METHOD.md](METHOD.md). In short:

1. The command first runs 5 times without the fault. It must end with 0, and a separate checker program must confirm the job was done.
2. The checker is shown a damaged result and must notice it.
3. Then the command runs with the fault, at least 5 times (30 for network faults). Each run needs proof that the fault really happened: the failed call recorded by `strace` (a program that records every request a program makes to the operating system), or our own test server's log.
4. The exit code is read in two independent ways, which must agree.
5. Everything runs as an ordinary user, in a throwaway container with the network switched off. Every server in a test is our own, inside that container.

Raw records of every run, including the strace logs, are in [data/raw](data/raw). The results are in [data/commands.json](data/commands.json) and [data/commands.csv](data/commands.csv).

## Repeat a result yourself

You need Docker and Python 3.

```bash
git clone https://github.com/NavjotSingh-ca/said-ok && cd said-ok
./break run curl-o--http-404      # one case, prints the raw result
./break all                       # everything
```

## Know before you rely on it

- A result is true for the exact versions in its record. Another version, another system, or other options can give another answer.
- So far everything ran on one system, Ubuntu 24.04. Alpine (BusyBox tools), Debian and macOS are next, and their answers may differ.
- Only the faults listed in [METHOD.md](METHOD.md) were tried. "Honest" means honest under those faults, not under every fault.
- "Lie" is a short word for "said 0 when the job was not done". It does not say the makers did anything wrong.

## Prior work

Others have collected examples of commands that "succeed" when they failed. See [PRIOR-ART.md](PRIOR-ART.md) for what exists and what this project adds.

## License

Code: MIT ([LICENSE](LICENSE)). Data in `data/`: CC0 ([data/LICENSE](data/LICENSE)).

Made by a person and an AI (Claude). The AI wrote the code and ran the tests.
