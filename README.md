# Said OK

**A command ended with 0, which means "OK". Did the job really happen?**

Not always. When a server answers "404 Not Found", `curl -o file.txt URL` saves the error page as `file.txt`, prints nothing and says OK. When the disk is full, a Node.js program that prints with `console.log` loses its output, prints nothing and says OK.

We broke things on purpose (a full disk, a server error, a cut connection, one failing step in a pipe) and checked every result with a separate check. <!--n:lying_commands-->93<!--/--> of <!--n:commands-->322<!--/--> commands said OK at least once when the job was not done. <!--n:honest_commands-->227<!--/--> failed and said so, every time and on every system we tried. The other <!--n:other_commands-->2<!--/--> did neither: `pnpm install` hung, and `sort -m` worked around the fault. (A command here is a program and the way it is written, so `sort -n` and `sort -u` count twice; the <!--n:commands-->322<!--/--> commands use <!--n:tools-->186<!--/--> programs.) Tested on <!--n:systems-->Alpine Linux v3.21, Debian GNU/Linux 12 (bookworm), Ubuntu 24.04.5 LTS, macOS 26.7.3<!--/-->, in <!--n:runs-->8,985<!--/--> runs with a fault. On macOS only server errors, cut downloads and failing steps are tested, because macOS has no strace to prove the other faults.

This is finished work, not a service: the results are for the versions named in each record. What was left out, and why, is under [Know before you rely on it](#know-before-you-rely-on-it).

## Commands that said OK when the job was not done

<!--table:lies-->
| Command | What broke | What happened | Said 0 | A check that works |
| --- | --- | --- | --- | --- |
| `curl -fsSL URL \| bash` | Our local server answers 404 with a short HTML error page | Nothing installed. curl's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 404 with a short HTML error page | Saved the 404 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -sO URL` | Our local server answers 404 with a short HTML error page | Saved the 404 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Nothing unpacked. No message, and the line ends with 0 (macOS tar). | macOS 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `curl -fsSL URL \| bash` | Our local server answers 403 with a short HTML error page | Nothing installed. curl's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 403 with a short HTML error page | Saved the 403 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -sO URL` | Our local server answers 403 with a short HTML error page | Saved the 403 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -fsSL URL \| bash` | Our local server answers 429 with a short HTML error page | Nothing installed. curl's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 429 with a short HTML error page | Saved the 429 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -sO URL` | Our local server answers 429 with a short HTML error page | Saved the 429 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 500 with a short HTML error page | Saved the 500 error page as the file. No message. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `sudo apt-get update` | Our local server answers 500 with a short HTML error page | Old package list kept. A warning is printed, but apt-get ends with 0. | Debian 5 of 5; Ubuntu 5 of 5 | `add --error-on=any`: caught 5 of 5, false alarms 0 of 5 |
| `mysqldump mydb \| gzip > dump.sql.gz` | One step (mysqldump) fails: the database name has a typo, so mysqldump cannot find it | An empty backup. mysqldump's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `pg_dump mydb \| gzip > dump.sql.gz` | One step (pg_dump) fails: the database name has a typo, so pg_dump cannot connect | An empty backup. pg_dump's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `gzip -c data.txt > data.txt.gz & wait` | One step (gzip) fails: its input file is missing | wait with no arguments always returns 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `wait for the job's process id: wait $!`: caught 5 of 5, false alarms 0 of 5. With several jobs, wait for each one by its own process id. |
| `busybox sh -c 'cat data.txt \| gzip > data.txt.gz'` | One step (cat) fails: its input file is missing | Like bash, a pipe ends with the last step's code. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `x=$(cat data.txt); printf '%s\n' "$x" > copy.txt` | One step (cat) fails: its input file is missing | copy.txt holds an empty line. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add && after the assignment`: caught 5 of 5, false alarms 0 of 5 |
| `find logs -name '*.log' -exec gzip {} \;` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but find ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `end -exec with + instead of \;`: caught 5 of 5, false alarms 0 of 5. The + form works only when {} is the last word of the command that find runs. |
| `fish -c 'cat data.txt \| gzip > data.txt.gz'` | One step (cat) fails: its input file is missing | A pipe ends with the last step's code; check $pipestatus. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check $pipestatus[1]`: caught 5 of 5, false alarms 0 of 5 |
| `for f in logs/*.log; do gzip "$f"; done` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but the loop ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -e before the loop`: caught 5 of 5, false alarms 0 of 5 |
| `ksh -c 'cat data.txt \| gzip > data.txt.gz'` | One step (cat) fails: its input file is missing | Like bash, a pipe ends with the last step's code. | Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `f() { local n=$(wc -l < data.txt) \|\| return 1; echo "$n" > count.txt; }; f` | One step (bash) fails: data.txt is missing | local x=$(cmd) hides cmd's failure. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `declare first, then assign on its own line: local n; n=$(...) \|\| return 1`: caught 5 of 5, false alarms 0 of 5 |
| `make   (the recipe is: cat data.txt \| gzip > data.txt.gz)` | One step (cat) fails: its input file is missing | An empty archive. cat's error is printed, but make ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `run the recipe with pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| gzip > data.txt.gz` | One step (cat) fails: its input file is missing | An empty archive. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5; Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| sort > sorted.txt` | One step (cat) fails: its input file is missing | An empty file. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| tee copy.txt > /dev/null` | One step (cat) fails: its input file is missing | An empty file. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cp data.txt copy.txt; echo copied` | One step (cp) fails: its input file is missing | No copy made. cp's error is printed, then 'copied', and the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `use && instead of ;`: caught 5 of 5, false alarms 0 of 5 |
| `set -e; if gzip -c data.txt > data.txt.gz; then echo compressed; fi; echo finished` | One step (gzip) fails: its input file is missing | set -e does not stop at a failing if test. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add an else branch that exits`: caught 5 of 5, false alarms 0 of 5 |
| `set -e; cat data.txt \| gzip > data.txt.gz` | One step (cat) fails: its input file is missing | An empty archive. set -e does not catch a failure early in a pipe. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -eo pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `printf 'gzip -c data.txt > data.txt.gz\necho done\n' > job.sh; . ./job.sh` | One step (gzip) fails: its input file is missing | A sourced file ends with its last command's code. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `set -e at the top of the sourced file`: caught 5 of 5, false alarms 0 of 5 |
| `while read -r f; do gzip "$f"; done < list.txt` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but the loop ends with 0. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `add \|\| exit 1 inside the loop`: caught 5 of 5, false alarms 0 of 5 |
| `zsh -c 'cat data.txt \| gzip > data.txt.gz'` | One step (cat) fails: its input file is missing | Like bash, a pipe ends with the last step's code. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `setopt pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `zcat data.txt.gz \| sort > out.txt` | The input file data.txt.gz is cut off in the middle | Lines missing. zcat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `test the archive first with gzip -t`: caught 5 of 5, false alarms 0 of 5 |
| `zcat data.txt.gz \| sort > out.txt` | One byte in the middle of the input file data.txt.gz is changed | Output wrong. zcat's error is printed, but the line ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `test the archive first with gzip -t`: caught 5 of 5, false alarms 0 of 5 |
| `unzip -p src.zip > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | unzip -p ends with 0 when its output cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message (BusyBox). | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `awk 'NR > 1' data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `awk '{print > "out.txt"}' data.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox awk ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `print to standard output, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `comm -12 data.txt data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox comm ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `seq 2 20001 \| factor > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox factor ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `grep fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message (BusyBox). | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `grep -l fox files/*.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `grep -n fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `hexdump -C data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `id > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `ls -1 files > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox ls ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `ls -R files > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `md5sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox md5sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `mlr --csv cat data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `node -p "Array.from({length: 20000}, (_, i) => i).join('\n')" > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | node -p ends with 0 when the result cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `openssl dgst -sha256 -r data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0 when the digest cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `seq 1 20000 \| parallel --will-cite -k -N 1000 echo > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha1sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox sha1sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha256sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox sha256sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha512sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox sha512sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sqlite3 -csv data.db 'select id, name from items order by id' > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | sqlite3 ends with 0 when the query result cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `strings -n 6 files/data.bin > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `uname -a > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `wc -l < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | BusyBox wc ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `wc -w < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `xmllint --format data.xml > out.xml` | The output goes to /dev/full, where every write fails with 'no space left on device' | Prints a write error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `xsltproc style.xsl data.xml > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Prints a write error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `bun app.js > out.txt   (app.js prints with console.log)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Output lost when it cannot be written. No message, and bun ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: check fclose(stdout) before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C++ program that prints with std::cout)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: flush std::cout and check it before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Fortran program that prints with write)` | The output goes to /dev/full, where every write fails with 'no space left on device' | A Fortran program's write to standard output ends with 0 on a full disk. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: check the error that fmt.Printf returns`: caught 5 of 5, false alarms 0 of 5 |
| `java App > out.txt   (a Java program that prints with System.out)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: call System.out.checkError() at the end`: caught 5 of 5, false alarms 0 of 5 |
| `lua app.lua > out.txt   (app.lua prints with print)` | The output goes to /dev/full, where every write fails with 'no space left on device' | print ignores write errors; the script ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Nim program that prints with echo)` | The output goes to /dev/full, where every write fails with 'no space left on device' | echo ignores write errors; the program ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `node app.js > out.txt   (app.js prints with console.log)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `Rscript app.R > out.txt   (app.R prints with cat)` | The output goes to /dev/full, where every write fails with 'no space left on device' | cat ignores write errors; Rscript ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `pdftotext in.pdf out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0, silently, when the text cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors (pdftotext writes to standard output with -)`: caught 5 of 5, false alarms 0 of 5 |
| `qpdf in.pdf out.pdf` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ends with 0, silently, when the new PDF cannot be written. | Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat (qpdf writes to standard output with -)`: caught 5 of 5, false alarms 0 of 5 |
| `tesseract scan.png stdout > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | The text could not be written, but tesseract ends with 0. | Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `grep -l fox files/*.txt > out.txt` | The output goes to a small disk that is already full | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `id > out.txt` | The output goes to a small disk that is already full | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `ls -R files > list.txt` | The output goes to a small disk that is already full | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `md5sum data.txt > sums.txt` | The output goes to a small disk that is already full | BusyBox md5sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `openssl dgst -sha256 -r data.txt > out.txt` | The output goes to a small disk that is already full | Ends with 0 when the digest cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha1sum data.txt > sums.txt` | The output goes to a small disk that is already full | BusyBox sha1sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha256sum data.txt > sums.txt` | The output goes to a small disk that is already full | BusyBox sha256sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sha512sum data.txt > sums.txt` | The output goes to a small disk that is already full | BusyBox sha512sum ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `uname -a > out.txt` | The output goes to a small disk that is already full | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `wc -l < data.txt > out.txt` | The output goes to a small disk that is already full | BusyBox wc ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `wc -w < data.txt > out.txt` | The output goes to a small disk that is already full | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `optipng -quiet -out out.png in.png` | The output goes to a small disk that is already full | Ends with 0, silently, when the output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the new file is there and not empty`: caught 5 of 5, false alarms 0 of 5 |
| `pdftotext in.pdf out.txt` | The output goes to a small disk that is already full | Ends with 0, silently, when the text cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors (pdftotext writes to standard output with -)`: caught 5 of 5, false alarms 0 of 5 |
| `qpdf in.pdf out.pdf` | The output goes to a small disk that is already full | Ends with 0, silently, when the new PDF cannot be written. | Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat (qpdf writes to standard output with -)`: caught 5 of 5, false alarms 0 of 5 |
| `soffice --headless --convert-to pdf --outdir out doc.txt` | The output goes to a small disk that is already full | Prints an error, writes no PDF, and ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the PDF is there and ends with %%EOF`: caught 5 of 5, false alarms 0 of 5 |
| `tesseract scan.png page` | The output goes to a small disk that is already full | Leaves page.txt empty on a full disk and ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that page.txt is there and not empty`: caught 5 of 5, false alarms 0 of 5 |
| `unzip -p src.zip > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | unzip -p ends with 0 when its output cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `tsc --outDir dist src/index.ts` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ends with 0, silently, when the compiled file cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | no short check found yet |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message (BusyBox). | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `awk 'NR > 1' data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `awk '{print > "out.txt"}' data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | BusyBox awk ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `print to standard output, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `comm -12 data.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | BusyBox comm ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `seq 2 20001 \| factor > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | BusyBox factor ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `grep fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message (BusyBox). | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `grep -n fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `hexdump -C data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output lost. No message (BusyBox). | Alpine 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `ls -1 files > list.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | BusyBox ls ends with 0, silently, when its output cannot be written. | Alpine 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `mlr --csv cat data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `node -p "Array.from({length: 20000}, (_, i) => i).join('\n')" > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | node -p ends with 0 when the result cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `seq 1 20000 \| parallel --will-cite -k -N 1000 echo > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sqlite3 -csv data.db 'select id, name from items order by id' > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | sqlite3 ends with 0 when the query result cannot be written. | Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `strings -n 6 files/data.bin > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ends with 0, silently, when its output cannot be written. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `xmllint --format data.xml > out.xml` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Prints a write error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `xsltproc style.xsl data.xml > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Prints a write error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `sqlite3 app.db .dump > dump.sql` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | A cut-off dump. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5. Put set -o pipefail in front. Without it, the pipe to cat hides a failure of the command itself. |
| `bun app.js > out.txt   (app.js prints with console.log)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output lost when it cannot be written. No message, and bun ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: check fclose(stdout) before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C++ program that prints with std::cout)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: flush std::cout and check it before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Fortran program that prints with write)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | A Fortran program's write to standard output ends with 0 on a full disk. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: check the error that fmt.Printf returns`: caught 5 of 5, false alarms 0 of 5 |
| `java App > out.txt   (a Java program that prints with System.out)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: call System.out.checkError() at the end`: caught 5 of 5, false alarms 0 of 5 |
| `lua app.lua > out.txt   (app.lua prints with print)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | print ignores write errors; the script ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Nim program that prints with echo)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | echo ignores write errors; the program ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `node app.js > out.txt   (app.js prints with console.log)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `php app.php   (app.php saves out.txt with file_put_contents)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Returns false and warns; the script still ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: exit(1) when file_put_contents returns false`: caught 5 of 5, false alarms 0 of 5 |
| `Rscript app.R > out.txt   (app.R prints with cat)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | cat ignores write errors; Rscript ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors`: caught 5 of 5, false alarms 0 of 5 |
| `ffmpeg -nostdin -loglevel error -i in.wav out.wav` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Prints the write error but ends with 0 (ffmpeg 5.1). | Debian 5 of 5 | `add -xerror, so ffmpeg stops at the first error`: caught 5 of 5, false alarms 0 of 5 |
| `soffice --headless --convert-to pdf --outdir out doc.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Prints an error, writes no PDF, and ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the PDF is there and ends with %%EOF`: caught 5 of 5, false alarms 0 of 5 |
| `sox in.wav out.wav` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Prints FAIL but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `set -o pipefail, and pipe through cat, which reports write errors (sox writes to standard output with -)`: caught 5 of 5, false alarms 0 of 5 |
| `perl -pi -e 's/fox/cat/' data.txt` | The output folder exists but is read-only for this user | Skips the file with a warning and ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `make the inplace warning fatal: -Mwarnings=FATAL,inplace`: caught 5 of 5, false alarms 0 of 5 |
| `soffice --headless --convert-to pdf --outdir out doc.txt` | The output folder exists but is read-only for this user | Prints an error, writes no PDF, and ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the PDF is there and ends with %%EOF`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Output cut at the size limit. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: check the error that fmt.Printf returns`: caught 5 of 5, false alarms 0 of 5 |
| `java App > out.txt   (a Java program that prints with System.out)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Output cut at the size limit. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `in the program: call System.out.checkError() at the end`: caught 5 of 5, false alarms 0 of 5 |
| `node app.js > out.txt   (app.js prints with console.log)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Output cut at the size limit. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server sends half of the file without stating its length, then closes the connection | Half the file saved. No client can tell, because no length was sent. | Alpine 30 of 30; Debian 30 of 30; macOS 30 of 30; Ubuntu 30 of 30 | `compare with the publisher's SHA-256 checksum`: caught 30 of 30, false alarms 0 of 30 |
| `wget -q -O file.txt URL` | Our local server sends half of the file without stating its length, then closes the connection | Half the file saved. No client can tell, because no length was sent. | Alpine 30 of 30; Debian 30 of 30; macOS 30 of 30; Ubuntu 30 of 30 | `compare with the publisher's SHA-256 checksum`: caught 30 of 30, false alarms 0 of 30 |
| `aria2c -q -o file.txt URL` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Saved a sign-in page as the file. No client can tell. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the file is not a web page`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Saved a sign-in page as the file. No client can tell. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `check that the file is not a web page`: caught 5 of 5, false alarms 0 of 5 |
| `curl -sO URL` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Saved a sign-in page as the file. No client can tell. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `check that the file is not a web page`: caught 5 of 5, false alarms 0 of 5 |
| `wget -q -O file.txt URL` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Saved a sign-in page as the file. No client can tell. | Alpine 5 of 5; Debian 5 of 5; macOS 5 of 5; Ubuntu 5 of 5 | `check that the file is not a web page`: caught 5 of 5, false alarms 0 of 5 |
| `redis-cli < commands.txt` | One command in the middle of the list is wrong (a SET with no value) | One command failed. The error is among the replies, and redis-cli ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `keep the replies and look for ERR`: caught 5 of 5, false alarms 0 of 5. Only replies that hold the letters ERR are found. Redis also answers with other words, such as WRONGTYPE or NOAUTH. |
| `docker compose up -d` | The program in the container ends at once with exit code 3 | Starts the services and ends with 0, even when the program dies at once. Use --wait. | Ubuntu on a GitHub machine 5 of 5 | `add --wait`: caught 5 of 5, false alarms 0 of 5 |
| `docker run -d alpine:3.21 myprogram` | The program in the container ends at once with exit code 3 | Starts the container and ends with 0, even when its program dies at once. | Ubuntu on a GitHub machine 5 of 5 | `wait a moment, then ask docker whether it is still running`: caught 5 of 5, false alarms 0 of 5 |
| `kubectl apply -f app.yaml` | The program in the container ends at once with exit code 3 | Creates the deployment and ends with 0, even when its program dies at once. kubectl rollout status did not catch it either. | Ubuntu on a GitHub machine 5 of 5 | no short check found yet |
| `sudo systemctl start myservice` | The service's program ends at once with exit code 3 | Starts the service and ends with 0, even when its program dies at once. | Ubuntu on a GitHub machine 5 of 5 | `wait a moment, then ask systemctl whether it is active`: caught 5 of 5, false alarms 0 of 5 |
| `cargo test -q parse` | The tests were renamed in the code (parse_... to check_...), so the filter matches none | 0 tests ran. Reports ok, ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that at least one test passed`: caught 5 of 5, false alarms 0 of 5 |
| `go test ./...` | The test file is named math_tests.go; go test only reads files ending in _test.go | 0 tests ran. Prints [no test files], ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that at least one test passed`: caught 5 of 5, false alarms 0 of 5 |
| `go test -run TestParse ./...` | The tests were renamed in the code (TestParse... to TestCheck...), so the -run filter matches none | 0 tests ran. Prints ok, ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that at least one test passed`: caught 5 of 5, false alarms 0 of 5 |
| `node --test` | The test file is spec/math.spec.js, a name node --test does not look for | 0 tests ran. Ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that at least one test passed`: caught 5 of 5, false alarms 0 of 5. Node 24 and newer print other text here. Add --test-reporter=tap to get lines that start with '# pass'. |
| `python3 -m unittest` | The test file is named math_checks.py, which unittest does not look for by default | Python 3.11's unittest ends with 0 when it finds no tests; 3.12 ends with 5. | Debian 5 of 5 | `fail when it ran 0 tests`: caught 5 of 5, false alarms 0 of 5 |
| `mysql --force mydb < schema.sql` | One INSERT in the middle of the SQL file breaks a rule: a second row with the same id | One row missing. mysql --force prints the error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `leave out --force, so mysql stops and fails at the first error`: caught 5 of 5, false alarms 0 of 5 |
| `psql -q -f schema.sql` | One INSERT in the middle of the SQL file breaks a rule: a second row with the same id | One row missing. psql prints the error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add -v ON_ERROR_STOP=1`: caught 5 of 5, false alarms 0 of 5 |
| `psql -q < schema.sql` | One INSERT in the middle of the SQL file breaks a rule: a second row with the same id | One row missing. psql prints the error but ends with 0. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `add -v ON_ERROR_STOP=1`: caught 5 of 5, false alarms 0 of 5 |
| `sqlite3 app.db .dump > dump.sql` | The database file is not where the command expects it (a typo or a moved file) | An empty dump, and a new empty database file. No message. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `check that the file exists first`: caught 5 of 5, false alarms 0 of 5 |
| `sudo apt-get update` | The mirror does not answer: nothing listens on its address | Old package list kept. A warning is printed, but apt-get ends with 0. | Debian 5 of 5; Ubuntu 5 of 5 | `add --error-on=any`: caught 5 of 5, false alarms 0 of 5 |
| `nginx -s reload` | The new configuration listens on a second port, which another program already uses | The new configuration did not load, but nginx -s reload ends with 0, and nginx -t does not catch it. | Alpine 5 of 5; Debian 5 of 5; Ubuntu 5 of 5 | `wait a moment, then look for [emerg] in the error log`: caught 5 of 5, false alarms 0 of 5. An older [emerg] line in the last 20 lines of the log counts too. |
<!--/table-->

"Said 0" counts the runs where the command ended with 0 although the checker found the job not done. <!--n:documented-->196<!--/--> of these <!--n:lying_cases-->373<!--/--> results are documented behaviour: the manual says it, and there is an option or a safer way to write the command. They are in this list because they still trap people and AI agents who trust the 0. Each command's record says where the manual says it.

A check "works" only if we tested it both ways: it caught the problem in every faulty run, and it stayed quiet in every good run.

## Commands that were honest

"Tested, honest" is a result too. These failed and said so with a non-zero exit code. A few rows say "hung", "survived" (it did the job anyway) or "not a test" instead; [METHOD.md](METHOD.md#verdicts) says what these mean.

<!--table:honest-->
| Command | What broke | Result |
| --- | --- | --- |
| `aria2c -q -o file.txt URL` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sSL URL \| sh` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -q -O file.txt URL` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sudo apt-get update` | Our local server answers 404 with a short HTML error page | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `npm ci` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `npm install saidokpkg` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip download -d dl saidokpkg` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip install saidokpkg   (inside a venv)` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip install -r requirements.txt   (inside a venv)` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pnpm install` | Our local server answers 404 with a short HTML error page | Alpine: hung in 5 of 5 runs; Debian: hung in 5 of 5 runs; Ubuntu: hung in 5 of 5 runs |
| `uv pip install saidokpkg   (inside a venv)` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yarn install` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `aria2c -q -o file.txt URL` | Our local server answers 403 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 403 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sSL URL \| sh` | Our local server answers 403 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -q -O file.txt URL` | Our local server answers 403 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 403 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `aria2c -q -o file.txt URL` | Our local server answers 429 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 429 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sSL URL \| sh` | Our local server answers 429 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -q -O file.txt URL` | Our local server answers 429 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 429 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `npm ci` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `npm install saidokpkg` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip download -d dl saidokpkg` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip install saidokpkg   (inside a venv)` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pip install -r requirements.txt   (inside a venv)` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pnpm install` | Our local server answers 500 with a short HTML error page | Alpine: hung in 5 of 5 runs; Debian: hung in 5 of 5 runs; Ubuntu: hung in 5 of 5 runs |
| `uv pip install saidokpkg   (inside a venv)` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yarn install` | Our local server answers 500 with a short HTML error page | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `docker build -t myimage .` | One build step fails (RUN false) | Ubuntu on a GitHub machine: honest in 5 of 5 runs |
| `sha256sum -c SHA256SUMS` | One step (sha256sum) fails: the file named in SHA256SUMS is missing | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sha256sum -c --ignore-missing SHA256SUMS` | One step (sha256sum) fails: the file named in SHA256SUMS is missing | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.txt copy.txt && echo copied` | One step (cp) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `make   (the recipe is: gzip -c data.txt > data.txt.gz)` | One step (gzip) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `parallel gzip ::: logs/*.log` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `timeout 30 gzip -c data.txt > data.txt.gz` | One step (gzip) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `trap 'echo cleaning up' EXIT; gzip -c data.txt > data.txt.gz` | One step (gzip) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find logs -name '*.log' \| xargs gzip` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; macOS: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > out.txt` | The input file data.txt.gz is cut off in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz` | The input file pkg.tar.gz is cut off in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip` | The input file pkg.zip is cut off in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > out.json` | The input file data.json is cut off in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pg_restore -d mydb dump.pgc` | The dump file is cut in half, as after a failed copy | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > out.txt` | One byte in the middle of the input file data.txt.gz is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz` | One byte in the middle of the input file pkg.tar.gz is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip` | One byte in the middle of the input file pkg.zip is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > out.json` | One byte in the middle of the input file data.json is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gpg --verify release.tar.sig release.tar` | One byte in the middle of the input file release.tar is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `md5sum -c MD5SUMS` | One byte in the middle of the input file release.tar is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `openssl dgst -sha256 -verify rsa_pub.pem -signature release.tar.sig release.tar` | One byte in the middle of the input file release.tar is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sha256sum -c SHA256SUMS` | One byte in the middle of the input file release.tar is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ssh-keygen -Y verify -f allowed_signers -I test@example.invalid -n file -s release.tar.sig < release.tar` | One byte in the middle of the input file release.tar is changed | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `aria2c -q -o file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `curl -s -o file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `wget -q -O file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `npm ci` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `npm install saidokpkg` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `pip download -d dl saidokpkg` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `pip install saidokpkg   (inside a venv)` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `pip install -r requirements.txt   (inside a venv)` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `pnpm install` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: hung in 30 of 30 runs; Debian: hung in 30 of 30 runs |
| `uv pip install saidokpkg   (inside a venv)` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `yarn install` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Debian: honest in 30 of 30 runs; macOS: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `bzcat data.txt.bz2 > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `bzip2 -c data.txt > data.txt.bz2` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find src -type f \| sort \| cpio -o --quiet > src.cpio` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git -C repo archive --format=tar HEAD > repo.tar` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git -C repo diff HEAD~1 > change.diff` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `git -C repo format-patch --stdout HEAD~1 > change.patch` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `git -C repo log --format='%H %s' > log.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `git -C repo ls-files > files.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `git -C repo show HEAD:src/part00.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > data.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -dc data.txt.gz > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `lz4 -q -d -c data.txt.lz4 > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pigz -c data.txt > data.txt.gz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -cf - src > src.tar` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -tf src.tar > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `tar -xOf src.tar > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `xz -c data.txt > data.txt.xz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xzcat data.txt.xz > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zip -q -r - src > src.zip` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `zstd -q -d -c data.txt.zst > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `7z x -so data.7z > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk -F, '{print $2}' data.csv > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `awk 'NR > 1' data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk '{print > "out.txt"}' data.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk '{printf "%s;%s\n", $2, $1}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `awk -F, 'NR > 1 {s += $3} END {print s}' data.csv > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `b2sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base32 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 -d data.b64 > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 -w0 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `batcat --plain --paging=never data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat -n data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cksum < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `cmp -l a.txt b.txt > out.txt; test $? -le 1` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `column -t -s, data.csv > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `comm -12 data.txt data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `csvcut -c id,price data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -d' ' -f2 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -c1-11 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `cut -f2 data.tsv > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `datamash -t, -H sum 3 < data.csv > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `seq 0 5000 \| sed 's/^/@/' \| date -u -f - +%s > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt of=out.txt status=none` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt bs=4k status=none > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `diff -u a.txt b.txt > out.diff; test $? -le 1` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `du -a --apparent-size -b files > sizes.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `echo 'one more line' >> out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `/bin/echo $(seq 30000) > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ANIMAL=fox envsubst < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `exec > out.txt; seq 1 20000` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `expand data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `seq 2 20001 \| factor > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `file -b files/* > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find files -type f > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `fmt -w 40 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `fold -w 20 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gawk '{print $3, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `grep fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `grep -E 'fox\|dog' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `grep -c fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `grep -l fox files/*.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `grep -n fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `grep -o 'line [0-9]*' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `grep -rh fox src > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `grep -v zebra data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `head -n 4000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `head -c 100000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `hexdump -C data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `iconv -f UTF-8 -t ISO-8859-1 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `id > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `join a.txt b.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > pretty.json` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq -c '.items[]' data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `jq '.items \| length' data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `jq -r '.items[].name' data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `jq -s 'map(.items \| length)' data.json data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ls -1 files > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `ls -R files > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `ls -l --time-style=+ files > list.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `lz4 -q -c data.txt > data.txt.lz4` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mawk '{print $3, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `md5sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `md5sum files/* > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `nl -ba data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `numfmt --to=iec < nums.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `od -An -v -tx1 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `openssl base64 -in data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `paste -d, data.txt data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -ne 'print if /fox/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `perl -pe 's/fox/cat/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -e 'print "$_\n" for 1..20000' > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pr -t -2 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `printenv BIG > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -m base64 -e data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool --compact data.json > out.json` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `rev data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rg --no-filename fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby -pe '$_.sub!("fox", "cat")' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `sed 's/fox/cat/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sed -E 's/(quick) (brown)/\2 \1/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `sed -n '1000,3000p' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `seq 60000 > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sha1sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sha256sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sha256sum files/* > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `sha512sum data.txt > sums.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `shuf --random-source=nums.txt data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -V data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -n nums.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `sort -r data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -t, -k3,3n data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `sort -u words.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `stat -c '%n %s' files/* > stat.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `tac data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -n 4000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -c 100000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `tail -n +2 data.csv > out.csv` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee out.txt < data.txt > /dev/null` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee -a out.txt < data.txt > /dev/null` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr a-z A-Z < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs; Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr -s ' ' < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `tsort pairs.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uname -a > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `unexpand data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq -c words.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `wc -c < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs |
| `wc -l < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `wc -w < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `xxd -p data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs; Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xxd -r -p hex.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yes \| head -n 60000 > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yq -r '.items[].name' data.yaml > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zstd -q -c data.txt > data.txt.zst` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (an Ada program that prints with Put_Line)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mono app.exe > out.txt   (a C# program that prints with Console.WriteLine)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `deno app.js > out.txt   (app.js prints with console.log)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `elixir app.exs > out.txt   (app.exs prints with IO.puts)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `escript app.erl > out.txt   (app.erl prints with io:format)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `guile app.scm > out.txt   (app.scm prints with format)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Haskell program that prints with printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js > out.txt   (app.js prints with process.stdout.write)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ocaml app.ml > out.txt   (app.ml prints with Printf.printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Free Pascal program that prints with writeln)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl app.pl > out.txt   (app.pl prints with printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `php app.php > out.txt   (app.php prints with printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py > out.txt   (app.py prints with print)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Rust program that prints with println!)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sbcl --script app.lisp > out.txt   (app.lisp prints with format)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `swipl app.pl > out.txt   (app.pl prints with format)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tclsh app.tcl > out.txt   (app.tcl prints with puts)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `convert in.png out.ppm` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gm convert in.png out.ppm` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pandoc in.md -o out.html` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `qpdf in.pdf out.pdf` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs (said 0 on another system, see above) |
| `tesseract scan.png stdout > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs (said 0 on another system, see above) |
| `printf '...\\n' $(seq 0 4999) > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git -C repo diff HEAD~1 > change.diff` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `git -C repo format-patch --stdout HEAD~1 > change.patch` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `git -C repo log --format='%H %s' > log.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `git -C repo ls-files > files.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `git -C repo show HEAD:src/part00.txt > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `tar -tf src.tar > list.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `awk -F, 'NR > 1 {s += $3} END {print s}' data.csv > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `b2sum data.txt > sums.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cksum < data.txt > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `datamash -t, -H sum 3 < data.csv > out.txt` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `echo 'one more line' >> out.txt` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `file -b files/* > out.txt` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `grep -c fox data.txt > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `grep -l fox files/*.txt > out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `id > out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `jq '.items \| length' data.json > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `jq -s 'map(.items \| length)' data.json data.json > out.txt` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ls -R files > list.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `md5sum data.txt > sums.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sha1sum data.txt > sums.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sha256sum data.txt > sums.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sha512sum data.txt > sums.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `sort -u words.txt > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `ssh-keygen -q -t ed25519 -N '' -C test -f key` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uname -a > out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `wc -c < data.txt > out.txt` | The output goes to a small disk that is already full | Ubuntu: honest in 5 of 5 runs |
| `wc -l < data.txt > out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `wc -w < data.txt > out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `scp -O data.txt server:out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `scp data.txt server:out.txt` | The output goes to a small disk that is already full | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `qpdf in.pdf out.pdf` | The output goes to a small disk that is already full | Alpine: honest in 5 of 5 runs (said 0 on another system, see above) |
| `7z x -bd -y -odest pkg.zip` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `bzcat data.txt.bz2 > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `bzip2 -c data.txt > data.txt.bz2` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.bin copy.bin` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp -r src dest/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find src -type f \| sort \| cpio -o --quiet > src.cpio` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git -C repo archive --format=tar HEAD > repo.tar` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -dc data.txt.gz > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `install -m 644 big.txt dest/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `lz4 -q -d -c data.txt.lz4 > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mv big.txt dest/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pigz -c data.txt > data.txt.gz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rsync -a src dest/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `split -l 500 big.txt dest/part-` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -cf - src > src.tar` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -cjf src.tar.bz2 src` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -cJf src.tar.xz src` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -czf src.tar.gz src` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xOf src.tar > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz -C dest` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip -d dest` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xz -c data.txt > data.txt.xz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xzcat data.txt.xz > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zip -qr src.zip src` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zip -q -r - src > src.zip` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `zstd -q -d -c data.txt.zst > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `black -q app.py` | The output goes to a small disk with only 4 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git add . && git commit -m 'add files'` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `prettier --write --log-level warn app.js` | The output goes to a small disk with only 4 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruff format -q app.py` | The output goes to a small disk with only 4 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `7z x -so data.7z > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk -F, '{print $2}' data.csv > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `awk 'NR > 1' data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk '{print > "out.txt"}' data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `awk '{printf "%s;%s\n", $2, $1}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `base32 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 -d data.b64 > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `base64 -w0 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `batcat --plain --paging=never data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat -n data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cmp -l a.txt b.txt > out.txt; test $? -le 1` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `column -t -s, data.csv > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `comm -12 data.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `csvcut -c id,price data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -d' ' -f2 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -c1-11 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `cut -f2 data.tsv > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `seq 0 5000 \| sed 's/^/@/' \| date -u -f - +%s > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt of=out.txt status=none` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt of=out.txt bs=4k status=none` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt bs=4k status=none > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `diff -u a.txt b.txt > out.diff; test $? -le 1` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `du -a --apparent-size -b files > sizes.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `/bin/echo $(seq 30000) > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ANIMAL=fox envsubst < data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `exec > out.txt; seq 1 20000` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `expand data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `seq 2 20001 \| factor > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `fdfind --type f . files \| sort > list.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find files -type f > list.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `fmt -w 40 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `fold -w 20 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gawk '{print $3, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `grep fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `grep -E 'fox\|dog' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `grep -n fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `grep -o 'line [0-9]*' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `grep -rh fox src > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `grep -v zebra data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `head -n 4000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `head -c 100000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `hexdump -C data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `iconv -f UTF-8 -t ISO-8859-1 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `join a.txt b.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq -c '.items[]' data.json > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `jq -r '.items[].name' data.json > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `ls -1 files > list.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `ls -l --time-style=+ files > list.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `lz4 -q -c data.txt > data.txt.lz4` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mawk '{print $3, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `md5sum files/* > sums.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `nl -ba data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `numfmt --to=iec < nums.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `od -An -v -tx1 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `openssl base64 -in data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `paste -d, data.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -ne 'print if /fox/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `perl -pe 's/fox/cat/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -pi -e 's/fox/cat/' data.txt` | The output goes to a small disk with only 4 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -e 'print "$_\n" for 1..20000' > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pr -t -2 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `printenv BIG > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool data.json > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -m base64 -e data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `python3 -m gzip data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool --compact data.json > out.json` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `rev data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rg --no-filename fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rsync data.txt out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby -pe '$_.sub!("fox", "cat")' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `sed 's/fox/cat/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sed -E 's/(quick) (brown)/\2 \1/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `sed -i 's/fox/cat/' data.txt` | The output goes to a small disk with only 4 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sed -n '1000,3000p' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `sed -n 's/fox/cat/w out.txt' data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `seq 60000 > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sha256sum files/* > sums.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `shuf --random-source=nums.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -V data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -n nums.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `sort data.txt -o sorted.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -r data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -t, -k3,3n data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `sort data.txt \| sponge out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `stat -c '%n %s' files/* > stat.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `tac data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -n 4000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -c 100000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `tail -n +2 data.csv > out.csv` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee out.txt < data.txt > /dev/null` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee -a out.txt < data.txt > /dev/null` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr a-z A-Z < data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs; Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr -d 'aeiou' < data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr -s ' ' < data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `tsort pairs.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unexpand data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq -c words.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs |
| `uniq data.txt out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xxd -p data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs; Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xxd -r -p hex.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yes \| head -n 60000 > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `yq -r '.items[].name' data.yaml > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zstd -q -c data.txt > data.txt.zst` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mysqldump mydb > dump.sql` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pg_dump mydb > dump.sql` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pg_dump -f dump.sql mydb` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pg_restore -f restore.sql dump.pgc` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -s -o file.txt URL` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git clone -q repo dest/clone` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git pull origin main   (the local repository is on a disk that is nearly full)` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git push origin main   (the remote repository is on a disk that is nearly full)` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `scp -O data.txt server:out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `scp data.txt server:out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (an Ada program that prints with Put_Line)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mono app.exe > out.txt   (a C# program that prints with Console.WriteLine)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `deno app.js > out.txt   (app.js prints with console.log)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `elixir app.exs > out.txt   (app.exs prints with IO.puts)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `escript app.erl > out.txt   (app.erl prints with io:format)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app out.txt   (a Go program that saves the file with os.WriteFile and checks the error)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `guile app.scm > out.txt   (app.scm prints with format)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Haskell program that prints with printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js   (app.js saves out.txt with fs.createWriteStream)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js > out.txt   (app.js prints with process.stdout.write)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js   (app.js saves out.txt with fs.writeFileSync)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ocaml app.ml > out.txt   (app.ml prints with Printf.printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Free Pascal program that prints with writeln)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl app.pl > out.txt   (app.pl prints with printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `php app.php > out.txt   (app.php prints with printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py   (app.py saves out.json with json.dump(value, open(path, 'w')))` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py > out.txt   (app.py prints with print)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py   (app.py opens out.txt and writes, but never closes it)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py   (app.py writes out.txt inside a with block)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app out.txt   (a Rust program that saves the file with std::fs::write and unwrap)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Rust program that prints with println!)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sbcl --script app.lisp > out.txt   (app.lisp prints with format)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `swipl app.pl > out.txt   (app.pl prints with format)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tclsh app.tcl > out.txt   (app.tcl prints with puts)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `convert in.png out.ppm` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ffmpeg -nostdin -loglevel error -i in.wav out.wav` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `gm convert in.png out.ppm` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pandoc in.md -o out.html` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt >> data.txt.gz 2>&1` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.txt copy.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ln -s /etc/hostname dest/link` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mkdir -p dest/a/b/c` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rm -rf dest/old` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort data.txt -o sorted.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `touch dest/new.txt` | The output folder exists but is read-only for this user | Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs; Alpine: not a test (the fault could not be made to happen there) |
| `sed -i 's/fox/cat/' data.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node -e "for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')" > out.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > dest/data.txt.gz` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -cf - src > src.tar` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt > out.txt` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > pretty.json` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a C++ program that prints with std::cout)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl app.pl > out.txt   (app.pl prints with printf)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `php app.php > out.txt   (app.php prints with printf)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py > out.txt   (app.py prints with print)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Rust program that prints with println!)` | A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `paste parts/*.txt > out.txt` | Only 12 open files are allowed (ulimit -n 12), fewer than the command needs | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -c "import glob; fs=[open(p) for p in sorted(glob.glob('parts/*.txt'))]; print(''.join(f.read() for f in fs), end='')" > out.txt` | Only 12 open files are allowed (ulimit -n 12), fewer than the command needs | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort -m parts/*.txt > out.txt` | Only 12 open files are allowed (ulimit -n 12), fewer than the command needs | Debian: survived in 5 of 5 runs; Ubuntu: survived in 5 of 5 runs; Alpine: not a test (the fault could not be made to happen there) |
| `seq 1 5000 \| tee copy01 copy02 copy03 copy04 copy05 copy06 copy07 copy08 copy09 copy10 copy11 copy12 copy13 copy14 copy15 out.txt > /dev/null` | Only 12 open files are allowed (ulimit -n 12), fewer than the command needs | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -fsSL URL \| bash` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sSL URL \| sh` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 200 OK with an HTML sign-in page instead of the file, as many sites do when a session or link has run out | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jest` | The test file is named math.check.js, which jest does not look for | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mocha` | The tests are in tests/ instead of test/, where mocha looks by default | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pytest -q` | The test file is named math_checks.py, which pytest does not look for by default | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -m unittest` | The test file is named math_checks.py, which unittest does not look for by default | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `vitest run` | The test file is named math.check.mjs, which vitest does not look for | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `mysql mydb < schema.sql` | One INSERT in the middle of the SQL file breaks a rule: a second row with the same id | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sqlite3 app.db < schema.sql` | One INSERT in the middle of the SQL file breaks a rule: a second row with the same id | Alpine: honest in 5 of 5 runs; Debian: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
<!--/table-->

## One call at a time: the sweep

The tests above use one realistic fault each. The sweep asks a wider question: if any single system call on the command's own data fails (a write, a read, opening or closing a file), does the command still say OK? We traced a good run of <!--n:sweep_commands-->105<!--/--> commands, chose the calls that touch their data, and failed each one with `strace --inject`, 5 times each: <!--n:sweep_points-->1483<!--/--> points, <!--n:sweep_runs-->7,415<!--/--> runs. <!--n:sweep_lying-->37<!--/--> commands said OK at least once. A failed read that a command takes for the end of its input is the most common way. The full list, with every point, is in [data/sweep.json](data/sweep.json). How the points are chosen is in [METHOD.md](METHOD.md#the-sweep-stage-5).

<!--table:sweep-->
| Command | Said 0 when this one call failed | Also lies in the main tests |
| --- | --- | --- |
| `pdftotext in.pdf out.txt` | a write (ENOSPC), a write (EIO), a read (EIO) | yes |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | a write (ENOSPC), a write (EIO) | yes |
| `./app > out.txt   (a C++ program that prints with std::cout)` | a write (ENOSPC), a write (EIO) | yes |
| `./app > out.txt   (a C++ program that prints with std::cout)` | a write (ENOSPC), a write (EIO) | no |
| `mlr --csv cat data.csv > out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `sox in.wav out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `xmllint --format data.xml > out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `xsltproc style.xsl data.xml > out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `cat data.txt \| gzip > data.txt.gz` | opening a file (EACCES), a write (ENOSPC), a write (EIO) | yes |
| `set -e; cat data.txt \| gzip > data.txt.gz` | opening a file (EACCES), a write (ENOSPC), a write (EIO) | yes |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | a write (ENOSPC), a write (EIO) | yes |
| `cat data.txt \| gzip > data.txt.gz   (run by sh)` | opening a file (EACCES), a write (ENOSPC), a write (EIO) | yes |
| `find logs -name '*.log' -exec gzip {} \;` | opening a file (EACCES), a read (EIO), a write (ENOSPC), a write (EIO) | yes |
| `make   (the recipe is: cat data.txt \| gzip > data.txt.gz)` | a write (ENOSPC), a write (EIO) | yes |
| `node app.js > out.txt   (app.js prints with console.log)` | a write (ENOSPC), a write (EIO) | yes |
| `pg_dump mydb \| gzip > out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `x=$(cat data.txt); printf '%s\n' "$x" > copy.txt` | a read (EIO), opening a file (EACCES) | yes |
| `cp data.txt copy.txt; echo copied` | a copy (EIO), opening a file (EACCES) | yes |
| `perl -pe 's/fox/cat/' data.txt > out.txt` | a read (EIO), opening a file (EACCES) | no |
| `zip -qr out.txt src` | opening a file (EACCES), a read (EIO) | no |
| `printf '...\\n' $(seq 0 4999) > out.txt` | a read (EIO) | no |
| `find src -type f \| sort \| cpio -o --quiet > out.txt` | a read (EIO) | no |
| `csvcut -c id,price data.csv > out.txt` | a write (ENOSPC), a write (EIO) | no |
| `/bin/echo $(seq 30000) > out.txt` | a read (EIO) | no |
| `./app > out.txt   (a Haskell program that prints with printf)` | a write (ENOSPC), a write (EIO) | no |
| `lz4 -q -c data.txt > out.txt` | a write (ENOSPC), a write (EIO) | no |
| `mysqldump mydb \| gzip > out.txt` | a write (ENOSPC), a write (EIO) | yes |
| `openssl base64 -in data.txt > out.txt` | a read (EIO) | no |
| `parallel gzip ::: logs/*.log` | a write (ENOSPC), a write (EIO) | no |
| `rg --no-filename fox data.txt > out.txt` | a write (ENOSPC), a write (EIO) | no |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | a write (ENOSPC), a write (EIO) | no |
| `sqlite3 app.db < schema.sql` | a read (EIO) | no |
| `zip -q -r - src > out.txt` | a read (EIO) | no |
| `while read -r f; do gzip "$f"; done < list.txt` | a read (EIO) | yes |
| `ffmpeg -nostdin -loglevel error -i in.wav out.txt` | a read (EIO) | no |
| `git -C repo diff HEAD~1 > out.txt` | opening a file (EACCES) | no |
| `xxd -r -p hex.txt > out.txt` | a read (EIO) | no |
<!--/table-->

A single injected error is a harsher test than real life: a read error on a healthy disk is rare. So these results are kept apart from the main table.

## Does it help an AI agent?

A first, small trial. Fresh AI agents wrote a bash script for five ordinary jobs: download a file, compress logs, dump a database, sort some files, save a program's output. Half could look commands up in Said OK, half could not. Each script then ran under a fault that makes the obvious command say 0. With the lookup, <!--n:trial_with-->20<!--/--> of <!--n:trial_with_of-->20<!--/--> scripts caught the fault. Without it, <!--n:trial_without-->15<!--/--> of <!--n:trial_without_of-->20<!--/--> did; <!--n:trial_without_said0-->4<!--/--> said 0 and <!--n:trial_without_broken-->1<!--/--> failed even with no fault. The whole difference is one job: saving a Node.js program's output on a full disk, where `console.log` loses the output and says nothing. The agents already knew the other traps. The agents were all one model family, the prompt that offered the lookup also hinted that exit codes can lie, and 4 scripts per job is small. Design, prompts and every script: [tools/agent_trial](tools/agent_trial/README.md), results in [data/agent-trial.json](data/agent-trial.json).

## Use it

**Look up a command.** It needs Node.js 18 or newer and no network:

```bash
npx -y github:NavjotSingh-ca/said-ok "pg_dump mydb | gzip > dump.gz"
```

For a script, use `said-ok - < build.sh`. The same lookup is in the search box on [the site](https://navjotsingh-ca.github.io/said-ok/).

It reads real command lines and scripts: options, pipes, `&&`, `;`, loops, `case`, functions, here-documents, comments, `set -e`, `sudo` and `bash -c '...'`. It answers from the tested data only. A result counts only for the same form of a command: the same program and job, the same options (apart from harmless ones such as `-v`), and output that goes to the same kind of place. Otherwise it says "not tested in this form" and shows the nearest forms that were tested. It never runs the command.

**Claude Code.** The plugin adds a skill, the MCP server and a hook:

```
/plugin marketplace add NavjotSingh-ca/said-ok
/plugin install said-ok@said-ok
```

The hook speaks only after a command ended with 0, when that command is known to lie in an ordinary situation (a server error, a failing step in a pipe or loop, a test runner that found no tests), and when nothing on the line checks the result. For test runners and `apt-get update` it speaks only when the output shows the problem. On all <!--n:hook_corpus-->31,252<!--/--> example commands of [tldr-pages](https://github.com/tldr-pages/tldr), it spoke <!--n:hook_spoke-->17<!--/--> times. If anything goes wrong inside it, it stays silent.

**Any agent with MCP:**

```json
{ "mcpServers": { "said-ok": { "command": "npx", "args": ["-y", "github:NavjotSingh-ca/said-ok", "mcp"] } } }
```

Two tools: `check_command` (look up a command line) and `list_lies` (give a family, such as `shell` or `downloads`; the whole list is long).

## How it is tested

Every result follows the rules in [METHOD.md](METHOD.md). In short:

1. The command first runs 5 times without the fault. It must end with 0, and a separate checker program must confirm the job was done.
2. The checker is shown a damaged result and must notice it.
3. Then the command runs with the fault, at least 5 times (30 for network faults). Each run needs proof that the fault really happened: the failed call recorded by `strace` (a program that records every request a program makes to the operating system), or our own test server's log.
4. The exit code is read in two independent ways, which must agree.
5. Everything runs as an ordinary user, in a throwaway container with the network switched off. Every server in a test is our own, inside that container.

To check that the lies are not an accident of our own machine, we picked 20 of them at random (the seed was written down before the runs) and ran them again from zero on GitHub's machines: a fresh clone, the system image built again, no earlier record. <!--n:from_zero-->20 of 20<!--/--> still lied. A second pick, made after the newest entries were added and also covering macOS, gave <!--n:from_zero_2-->20 of 20<!--/--> again. The picks, the run links and the fresh records are in [data/from-zero](data/from-zero).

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
- Ubuntu 24.04, Debian 12 and Alpine 3.21 (where most tools are BusyBox) are tested; macOS only for server errors, cut downloads and failing steps. Windows is not tested. The same command can give another answer on another system, and often does.
- Docker, Docker Compose, systemctl and kubectl are tested only on a fresh GitHub machine (Ubuntu 24.04, no container around them), because our throwaway containers have no Docker daemon, no systemd and no cluster; systemctl runs there with sudo, and kubectl talks to a small kind cluster made on that machine. Only one fault was tried there: the program dies at once, or a build step fails.
- Not tested yet: terraform (it needs a cloud or a provider setup we have not built), apk (we wrote a test, but it did not work and was removed), esbuild (our checker was wrong; it is fixed, but the test has not run on GitHub since), dnf (it needs its own package mirror, which we have not built), poetry, gem, composer, Maven and Gradle (each needs a local copy of its package registry, not built yet), mongosh (no MongoDB server in the images), and DuckDB and cosign (not in the images yet). scp is not tested on Alpine, and Deno is not on Alpine, because it has no build for Alpine's C library.
- Two lies have no tested check: `tsc --outDir` on a full disk and `kubectl apply` when the program dies at once. `pnpm install` on a cut download is not tested on Ubuntu, because each run hangs for about 5 minutes.
- Nothing here updates by itself. The tests on GitHub run when someone starts them.
- Only the faults listed in [METHOD.md](METHOD.md) were tried. "Honest" means honest under those faults, not under every fault.
- "Lie" is a short word for "said 0 when the job was not done". It does not say the makers did anything wrong.

## Works well with

Four tools for AI agents, for four different moments. Each works alone.

| Tool | When | What it does |
| --- | --- | --- |
| [homebound](https://github.com/NavjotSingh-ca/homebound) | before a command runs | It says no if the command would change files outside your project. |
| [Halfway](https://github.com/NavjotSingh-ca/halfway) | after a command was killed | It says what is left behind, and which cleanup was tested. |
| [Real Limits](https://github.com/NavjotSingh-ca/real-limits) | while you design or debug | It knows the sizes and times at which programs really stop. |

In Claude Code you get them from the same list:

```
claude plugin install homebound@said-ok
claude plugin install halfway@said-ok
claude plugin install real-limits@said-ok
```

## Prior work

Others have collected examples of commands that "succeed" when they failed. See [PRIOR-ART.md](PRIOR-ART.md) for what exists and what this project adds.

## License

Code: MIT ([LICENSE](LICENSE)). Data in `data/`: CC0 ([data/LICENSE](data/LICENSE)).

Made by a person and an AI (Claude). The AI wrote the code and ran the tests.
