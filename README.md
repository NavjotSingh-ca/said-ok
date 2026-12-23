# Said OK

**A command ended with 0, which means "OK". Did the job really happen?**

Not always. When a server answers "404 Not Found", `curl -o file.txt URL` saves the error page as `file.txt`, prints nothing and says OK. When the disk is full, a Node.js program that prints with `console.log` loses its output, prints nothing and says OK.

We broke things on purpose (a full disk, a server error, a cut connection, one failing step in a pipe) and checked every result with a separate program. So far, <!--n:lying_commands-->23<!--/--> of <!--n:commands-->74<!--/--> commands said OK when the job was not done. The others were honest: they failed and said so. Tested on <!--n:systems-->Alpine Linux v3.21, Ubuntu 24.04.5 LTS<!--/-->, in <!--n:runs-->1460<!--/--> runs with a fault.

This is an early version. More commands, more faults and more systems are coming. See [PROGRESS.md](PROGRESS.md).

## Commands that said OK when the job was not done

<!--table:lies-->
| Command | What broke | What happened | Said 0 | A check that works |
| --- | --- | --- | --- | --- |
| `curl -sO URL` | Our local server answers 404 with a short HTML error page | Saved the 404 error page as the file. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -fsSL URL \| bash` | Our local server answers 404 with a short HTML error page | Nothing installed. curl's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 404 with a short HTML error page | Saved the 404 error page as the file. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server answers 500 with a short HTML error page | Saved the 500 error page as the file. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `add --fail (-f)`: caught 5 of 5, false alarms 0 of 5 |
| `x=$(cat data.txt); printf '%s\n' "$x" > copy.txt` | One step (cat) fails: its input file is missing | copy.txt holds an empty line. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `add && after the assignment`: caught 5 of 5, false alarms 0 of 5 |
| `find logs -name '*.log' -exec gzip {} \;` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but find ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `end -exec with + instead of \;`: caught 5 of 5, false alarms 0 of 5 |
| `for f in logs/*.log; do gzip "$f"; done` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but the loop ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `set -e before the loop`: caught 5 of 5, false alarms 0 of 5 |
| `make   (the recipe is: cat data.txt \| gzip > data.txt.gz)` | One step (cat) fails: its input file is missing | An empty archive. cat's error is printed, but make ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `run the recipe with pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| gzip > data.txt.gz` | One step (cat) fails: its input file is missing | An empty archive. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5; Alpine 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| sort > sorted.txt` | One step (cat) fails: its input file is missing | An empty file. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cat data.txt \| tee copy.txt > /dev/null` | One step (cat) fails: its input file is missing | An empty file. cat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `set -o pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `cp data.txt copy.txt; echo copied` | One step (cp) fails: its input file is missing | No copy made. cp's error is printed, then 'copied', and the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `use && instead of ;`: caught 5 of 5, false alarms 0 of 5 |
| `set -e; cat data.txt \| gzip > data.txt.gz` | One step (cat) fails: its input file is missing | An empty archive. set -e does not catch a failure early in a pipe. | Alpine 5 of 5; Ubuntu 5 of 5 | `set -eo pipefail`: caught 5 of 5, false alarms 0 of 5 |
| `while read -r f; do gzip "$f"; done < list.txt` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | One file not compressed. gzip's error is printed, but the loop ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | `add \|\| exit 1 inside the loop`: caught 5 of 5, false alarms 0 of 5 |
| `zcat data.txt.gz \| sort > out.txt` | The input file data.txt.gz is cut off in the middle | Lines missing. zcat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | no short check found yet |
| `zcat data.txt.gz \| sort > out.txt` | One byte in the middle of the input file data.txt.gz is changed | Output wrong. zcat's error is printed, but the line ends with 0. | Alpine 5 of 5; Ubuntu 5 of 5 | no short check found yet |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message (BusyBox). | Alpine 5 of 5 | no short check found yet |
| `grep fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message (BusyBox). | Alpine 5 of 5 | no short check found yet |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: check fclose(stdout) before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C++ program that prints with std::cout)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: flush std::cout and check it before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: check the error that fmt.Printf returns`: caught 5 of 5, false alarms 0 of 5 |
| `java App > out.txt   (a Java program that prints with System.out)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: call System.out.checkError() at the end`: caught 5 of 5, false alarms 0 of 5 |
| `node app.js > out.txt   (app.js prints with console.log)` | The output goes to /dev/full, where every write fails with 'no space left on device' | All output lost. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message (BusyBox). | Alpine 5 of 5 | no short check found yet |
| `grep fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message (BusyBox). | Alpine 5 of 5 | no short check found yet |
| `./app > out.txt   (a C program that prints with printf and returns 0)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: check fclose(stdout) before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a C++ program that prints with std::cout)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: flush std::cout and check it before returning`: caught 5 of 5, false alarms 0 of 5 |
| `./app > out.txt   (a Go program that prints with fmt.Printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: check the error that fmt.Printf returns`: caught 5 of 5, false alarms 0 of 5 |
| `java App > out.txt   (a Java program that prints with System.out)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `in the program: call System.out.checkError() at the end`: caught 5 of 5, false alarms 0 of 5 |
| `node app.js > out.txt   (app.js prints with console.log)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Output cut off where the disk filled up. No message. | Alpine 5 of 5; Ubuntu 5 of 5 | `use process.stdout.write instead of console.log`: caught 5 of 5, false alarms 0 of 5 |
| `curl -s -o file.txt URL` | Our local server sends half of the file without stating its length, then closes the connection | Half the file saved. No client can tell, because no length was sent. | Alpine 30 of 30; Ubuntu 30 of 30 | no short check found yet |
| `wget -q -O file.txt URL` | Our local server sends half of the file without stating its length, then closes the connection | Half the file saved. No client can tell, because no length was sent. | Alpine 30 of 30; Ubuntu 30 of 30 | no short check found yet |
<!--/table-->

"Said 0" counts the runs where the command ended with 0 although the checker found the job not done. <!--n:documented-->50<!--/--> of these <!--n:lying_cases-->62<!--/--> results are documented behaviour: the manual says it, and there is an option or a safer way to write the command. They are in this list because they still trap people and AI agents who trust the 0. Each command's record says where the manual says it.

A check "works" only if we tested it both ways: it caught the problem in every faulty run, and it stayed quiet in every good run.

## Commands that were honest

"Tested, honest" is a result too. These failed and said so with a non-zero exit code.

<!--table:honest-->
| Command | What broke | Result |
| --- | --- | --- |
| `aria2c -q -o file.txt URL` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sL URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -sSL URL \| sh` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -q -O file.txt URL` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `wget -qO- URL \| tar -xzf -` | Our local server answers 404 with a short HTML error page | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.txt copy.txt && echo copied` | One step (cp) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `make   (the recipe is: gzip -c data.txt > data.txt.gz)` | One step (gzip) fails: its input file is missing | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `parallel gzip ::: logs/*.log` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `find logs -name '*.log' \| xargs gzip` | One step (gzip) fails: logs/app2.log.gz already exists from an earlier day | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > out.txt` | The input file data.txt.gz is cut off in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz` | The input file pkg.tar.gz is cut off in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip` | The input file pkg.zip is cut off in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > out.json` | The input file data.json is cut off in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > out.txt` | One byte in the middle of the input file data.txt.gz is changed | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz` | One byte in the middle of the input file pkg.tar.gz is changed | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip` | One byte in the middle of the input file pkg.zip is changed | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > out.json` | One byte in the middle of the input file data.json is changed | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `aria2c -q -o file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `curl -s -o file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs; Ubuntu: honest in 30 of 30 runs |
| `wget -q -O file.txt URL` | Our local server states the full length, sends half of the file, then closes the connection | Alpine: honest in 30 of 30 runs |
| `bzip2 -c data.txt > data.txt.bz2` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > data.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pigz -c data.txt > data.txt.gz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xz -c data.txt > data.txt.xz` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `base64 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -d' ' -f2 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt of=out.txt status=none` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `grep fox data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `head -n 4000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `iconv -f UTF-8 -t ISO-8859-1 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `jq . data.json > pretty.json` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `paste -d, data.txt data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -pe 's/fox/cat/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool data.json > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sed 's/fox/cat/' data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -n 4000 data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee out.txt < data.txt > /dev/null` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr a-z A-Z < data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xxd -p data.txt > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl app.pl > out.txt   (app.pl prints with printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `php app.php > out.txt   (app.php prints with printf)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py > out.txt   (app.py prints with print)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Rust program that prints with println!)` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `printf '...\\n' $(seq 0 4999) > out.txt` | The output goes to /dev/full, where every write fails with 'no space left on device' | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `7z x -bd -y -o{outdir} pkg.zip` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `bzip2 -c data.txt > data.txt.bz2` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.bin copy.bin` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp -r src {outdir}/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gunzip -c data.txt.gz > data.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `pigz -c data.txt > data.txt.gz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `rsync -a src {outdir}/` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -czf src.tar.gz src` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tar -xzf pkg.tar.gz -C {outdir}` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `unzip -q pkg.zip -d {outdir}` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xz -c data.txt > data.txt.xz` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `zip -qr src.zip src` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `awk '{print $1, $2}' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `base64 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cat data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cut -d' ' -f2 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `dd if=data.txt of=out.txt status=none` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `grep fox data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Ubuntu: honest in 5 of 5 runs (said 0 on another system, see above) |
| `head -n 4000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `iconv -f UTF-8 -t ISO-8859-1 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `paste -d, data.txt data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl -pe 's/fox/cat/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 -m json.tool data.json > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sed 's/fox/cat/' data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort data.txt -o sorted.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tail -n 4000 data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tee out.txt < data.txt > /dev/null` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `tr a-z A-Z < data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `uniq data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `xxd -p data.txt > out.txt` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `curl -s -o file.txt URL` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `git clone -q repo {outdir}/clone` | The output goes to a small disk with only 16 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js   (app.js saves out.txt with fs.createWriteStream)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node app.js   (app.js saves out.txt with fs.writeFileSync)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `perl app.pl > out.txt   (app.pl prints with printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `php app.php > out.txt   (app.php prints with printf)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py > out.txt   (app.py prints with print)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py   (app.py opens out.txt and writes, but never closes it)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `python3 app.py   (app.py writes out.txt inside a with block)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `ruby app.rb > out.txt   (app.rb prints with puts)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `./app > out.txt   (a Rust program that prints with println!)` | The output goes to a small disk with only 8 KiB free, so it fills up in the middle | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `cp data.txt copy.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `gzip -c data.txt > data.txt.gz` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `sort data.txt -o sorted.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
| `node -e "for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')" > out.txt` | The output folder exists but is read-only for this user | Alpine: honest in 5 of 5 runs; Ubuntu: honest in 5 of 5 runs |
<!--/table-->

## One call at a time: the sweep

The tests above use one realistic fault each. The sweep asks a wider question: if any single system call on the command's own data fails (a write, a read, opening or closing a file), does the command still say OK? We traced a good run of <!--n:sweep_commands-->?<!--/--> commands, chose the calls that touch their data, and failed each one with `strace --inject`, 5 times each: <!--n:sweep_points-->?<!--/--> points, <!--n:sweep_runs-->?<!--/--> runs. <!--n:sweep_lying-->?<!--/--> commands said OK at least once. A failed read that a command takes for the end of its input is the most common way. The full list, with every point, is in [data/sweep.json](data/sweep.json). How the points are chosen is in [METHOD.md](METHOD.md#the-sweep-stage-5).

<!--table:sweep-->
<!--/table-->

A single injected error is a harsher test than real life: a read error on a healthy disk is rare. So these results are kept apart from the main table.

## Use it

**Look up a command.** It needs Node.js 18 or newer and no network:

```bash
npx -y github:NavjotSingh-ca/said-ok "pg_dump mydb | gzip > dump.gz"
```

It reads real command lines with options, pipes, `&&`, `;`, loops, `sudo` and `bash -c '...'`. It answers from the tested data only: when the command lies, what to check instead, or "not tested". It never runs the command.

**Claude Code.** The plugin adds a skill, the MCP server and a hook:

```
/plugin marketplace add NavjotSingh-ca/said-ok
/plugin install said-ok@said-ok
```

The hook speaks only after a command ended with 0, when that command is known to lie in an ordinary situation (a server error, a failing step in a pipe or loop, a test runner that found no tests), and when nothing on the line checks the result. For test runners and `apt-get update` it speaks only when the output shows the problem. On all <!--n:hook_corpus-->31,216<!--/--> example commands of [tldr-pages](https://github.com/tldr-pages/tldr), it spoke <!--n:hook_spoke-->18<!--/--> times. If anything goes wrong inside it, it stays silent.

**Any agent with MCP:**

```json
{ "mcpServers": { "said-ok": { "command": "npx", "args": ["-y", "github:NavjotSingh-ca/said-ok", "mcp"] } } }
```

Two tools: `check_command` (look up a command line) and `list_lies`.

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
