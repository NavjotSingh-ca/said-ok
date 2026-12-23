"""Stage 6 cases, part 6: more everyday forms, each writing to a full disk.

Programs that write the file themselves (dd of=, sort -o, sponge, rsync,
ssh-keygen -f), the print statements of four scripting languages and the
shell's own printf, and common tools not yet covered (paste, shuf, xxd,
hexdump, column, iconv, 7z, parallel, gawk, mawk).

Where the expected output is hard to compute here, it is made by the same
command run with no fault (see `reference` in cases_six_e.py and AUDIT.md).
"""

import base64
import os
import subprocess

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, write
from cases_six import COREUTILS, CSV_TEXT, setup_with
from cases_six_e import NUMS, SMALL, reference

LINES = TEXT.splitlines(keepends=True)
PAIRS = b"".join(b"n%05d n%05d\n" % (i, i + 1) for i in range(3000))
BIN = b"".join(bytes([i % 7]) * 3 + b"word%05d-%s" % (i, b"x" * (i % 9)) for i in range(6000))
UPTO = b"".join(b"%d\n" % i for i in range(1, 20001))

T = lambda exp: setup_with({"data.txt": TEXT}, exp)
N = lambda exp: setup_with({"nums.txt": NUMS}, exp)


def setup_files(ctx):
    for i in range(30):
        write(os.path.join(ctx.dir, "files", "f%02d.txt" % i), TEXT[: 1000 * (i + 1)])
    write(os.path.join(ctx.dir, "files", "data.bin"), BIN)


def setup_7z(ctx):
    write(os.path.join(ctx.dir, "data.txt"), TEXT)
    subprocess.run(["7z", "a", "-bd", "-bso0", "-bsp0", "data.7z", "data.txt"], cwd=ctx.dir, check=True)
    os.unlink(os.path.join(ctx.dir, "data.txt"))
    ctx.expected = TEXT


def key_ok(b):
    head = b.startswith(b"-----BEGIN OPENSSH PRIVATE KEY-----\n")
    tail = b.rstrip().endswith(b"-----END OPENSSH PRIVATE KEY-----")
    return b"a whole private key file" if head and tail else b"not a whole key file (%d bytes)" % len(b)


PY = "https://docs.python.org/3/library/functions.html#print"
FORMS = [
    # id, tool, command, setup, promise, url, version, output name, short output
    ("shuf", "shuf", "shuf --random-source=nums.txt data.txt > {out}", None,
     "shuf writes the lines in a random order.", COREUTILS + "shuf-invocation.html", "shuf --version | head -1", "out.txt", False),
    ("tsort", "tsort", "tsort pairs.txt > {out}", setup_with({"pairs.txt": PAIRS}, b"".join(b"n%05d\n" % i for i in range(3001))),
     "tsort writes the items in an order that keeps every pair in order.", COREUTILS + "tsort-invocation.html", "tsort --version | head -1", "out.txt", False),
    ("xxd-p", "xxd", "xxd -p data.txt > {out}", None,
     "xxd -p writes the file as plain hex.", "https://manpages.ubuntu.com/manpages/noble/man1/xxd.1.html", "xxd --version 2>&1 | head -1", "out.txt", False),
    ("hexdump-C", "hexdump", "hexdump -C data.txt > {out}", None,
     "hexdump -C writes a hex and text dump of the file.", "https://man7.org/linux/man-pages/man1/hexdump.1.html", "hexdump --version", "out.txt", False),
    ("strings", "strings", "strings -n 6 files/data.bin > {out}", None,
     "strings prints the runs of printable characters in the file.", "https://sourceware.org/binutils/docs/binutils/strings.html", "strings --version | head -1", "out.txt", False),
    ("file-b", "file", "file -b files/* > {out}", None,
     "file prints the kind of each file.", "https://man7.org/linux/man-pages/man1/file.1.html", "file --version | head -1", "out.txt", True),
    ("column-t", "column", "column -t -s, data.csv > {out}", None,
     "column -t writes the table with its columns lined up.", "https://man7.org/linux/man-pages/man1/column.1.html", "column --version", "out.txt", False),
    ("gawk-print", "gawk", "gawk '{print $3, $2}' data.txt > {out}", T(b"".join(l.split()[2] + b" " + l.split()[1] + b"\n" for l in TEXT.splitlines())),
     "gawk prints the chosen fields.", "https://www.gnu.org/software/gawk/manual/gawk.html", "gawk --version | head -1", "out.txt", False),
    ("mawk-print", "mawk", "mawk '{print $3, $2}' data.txt > {out}", T(b"".join(l.split()[2] + b" " + l.split()[1] + b"\n" for l in TEXT.splitlines())),
     "mawk prints the chosen fields.", "https://invisible-island.net/mawk/manpage/mawk.html", "mawk -W version 2>&1 | head -1", "out.txt", False),
    ("tr-upper", "tr", "tr a-z A-Z < data.txt > {out}", T(TEXT.upper()),
     "tr writes the text with the letters changed.", COREUTILS + "tr-invocation.html", "tr --version | head -1", "out.txt", False),
    ("base64-w0", "base64", "base64 -w0 data.txt > {out}", T(base64.b64encode(TEXT)),
     "base64 -w0 writes the encoded file on one line.", COREUTILS + "base64-invocation.html", "base64 --version | head -1", "out.txt", False),
    ("dd-of", "dd", "dd if=data.txt of={out} bs=4k status=none", T(TEXT),
     "dd copies the input to the output file.", COREUTILS + "dd-invocation.html", "dd --version | head -1", "out.txt", False),
    ("dd-stdout", "dd", "dd if=data.txt bs=4k status=none > {out}", T(TEXT),
     "dd copies the input to its standard output.", COREUTILS + "dd-invocation.html", "dd --version | head -1", "out.txt", False),
    ("uniq-outfile", "uniq", "uniq data.txt {out}", T(TEXT),
     "uniq writes the lines, without repeats, to the output file named after the input.", COREUTILS + "uniq-invocation.html", "uniq --version | head -1", "out.txt", False),
    ("sed-w", "sed", "sed -n 's/fox/cat/w {out}' data.txt", T(TEXT.replace(b"fox", b"cat")),
     "sed's w flag writes each changed line to the file.", "https://www.gnu.org/software/sed/manual/sed.html#The-_0022s_0022-Command", "sed --version | head -1", "out.txt", False),
    ("sponge", "sponge", "sort data.txt | sponge {out}", T(b"".join(sorted(LINES))),
     "sponge soaks up its input and writes it to the file.", "https://manpages.ubuntu.com/manpages/noble/man1/sponge.1.html", "dpkg-query -W -f '${Version}' moreutils", "out.txt", False),
    ("rsync-file", "rsync", "rsync data.txt {out}", T(TEXT),
     "rsync copies the file.", "https://download.samba.org/pub/rsync/rsync.1", "rsync --version | head -1", "out.txt", False),
    ("7z-x-so", "7z", "7z x -so data.7z > {out}", setup_7z,
     "7z x -so writes the unpacked file to standard output.", "https://7-zip.opensource.jp/chm/cmdline/switches/stdout.htm", "7z i | head -3 | tail -1", "out.txt", False),
    ("parallel-k", "parallel", "seq 1 20000 | parallel --will-cite -k -N 1000 echo > {out}", None,
     "parallel runs the command for each group of lines and writes their output in order.", "https://www.gnu.org/software/parallel/man.html", "parallel --version | head -1", "out.txt", False),
    ("ssh-keygen-f", "ssh-keygen", "ssh-keygen -q -t ed25519 -N '' -C test -f {out}", setup_with({}, b"a whole private key file"),
     "ssh-keygen -f writes the new key to the file.", "https://man.openbsd.org/ssh-keygen", "ssh -V 2>&1", "key", True),
    ("perl-print", "perl", "perl -e 'print \"$_\\n\" for 1..20000' > {out}", setup_with({}, UPTO),
     "print writes the text to standard output.", "https://perldoc.perl.org/functions/print", "perl -e 'print $^V'", "out.txt", False),
    ("exec-redirect", "bash", "exec > {out}; seq 1 20000", setup_with({}, UPTO),
     "exec > file sends the rest of the script's output to the file.", "https://www.gnu.org/software/bash/manual/bash.html#index-exec", "bash --version | head -1", "out.txt", False),
    ("uname-a", "uname", "uname -a > {out}", None,
     "uname -a prints the system's details.", COREUTILS + "uname-invocation.html", "uname --version | head -1", "out.txt", True),
    ("id", "id", "id > {out}", None,
     "id prints the user's ids and groups.", COREUTILS + "id-invocation.html", "id --version | head -1", "out.txt", True),
    ("tail-n-plus", "tail", "tail -n +2 data.csv > {out}", setup_with({"data.csv": CSV_TEXT}, b"".join(CSV_TEXT.splitlines(keepends=True)[1:])),
     "tail -n +2 prints the file from its second line on.", COREUTILS + "tail-invocation.html", "tail --version | head -1", "out.csv", False),
    ("grep-n", "grep", "grep -n fox data.txt > {out}", T(b"".join(b"%d:" % (i + 1) + l for i, l in enumerate(LINES))),
     "grep -n prints each matching line with its line number.", "https://www.gnu.org/software/grep/manual/grep.html", "grep --version | head -1", "out.txt", False),
    ("grep-l", "grep", "grep -l fox files/*.txt > {out}", None,
     "grep -l prints the names of the files that match.", "https://www.gnu.org/software/grep/manual/grep.html", "grep --version | head -1", "out.txt", True),
    ("wc-w", "wc", "wc -w < data.txt > {out}", T(b"%d\n" % len(TEXT.split())),
     "wc -w prints the number of words.", COREUTILS + "wc-invocation.html", "wc --version | head -1", "out.txt", True),
    ("xxd-r-p", "xxd", "xxd -r -p hex.txt > {out}", setup_with({"hex.txt": b"\n".join(TEXT.hex().encode()[i:i + 60] for i in range(0, len(TEXT) * 2, 60)) + b"\n"}, TEXT),
     "xxd -r -p turns plain hex back into the bytes.", "https://manpages.ubuntu.com/manpages/noble/man1/xxd.1.html", "xxd --version 2>&1 | head -1", "out.txt", False),
    ("ls-R", "ls", "ls -R files > {out}", None,
     "ls -R lists the folder and every folder under it.", COREUTILS + "ls-invocation.html", "ls --version | head -1", "list.txt", True),
    ("jq-s", "jq", "jq -s 'map(.items | length)' data.json data.json > {out}", setup_with({"data.json": __import__("cases_six_e").JSONB}, b"[\n  3000,\n  3000\n]\n"),
     "jq -s reads all inputs into one list and prints the result.", "https://jqlang.org/manual/", "jq --version", "out.txt", True),

    ("awk-NR", "awk", "awk 'NR > 1' data.csv > {out}", setup_with({"data.csv": CSV_TEXT}, b"".join(CSV_TEXT.splitlines(keepends=True)[1:])),
     "awk prints the lines the pattern chooses.", "https://www.gnu.org/software/gawk/manual/gawk.html", "awk -W version 2>&1 | head -1", "out.csv", False),
    ("sort-V", "sort", "sort -V data.txt > {out}", T(b"".join(sorted(LINES, key=lambda l: int(l.split()[1])))),
     "sort -V sorts numbers inside the text by their value.", COREUTILS + "sort-invocation.html", "sort --version | head -1", "out.txt", False),
    ("cat-n", "cat", "cat -n data.txt > {out}", T(b"".join(b"%6d\t" % (i + 1) + l for i, l in enumerate(LINES))),
     "cat -n writes the lines with line numbers.", COREUTILS + "cat-invocation.html", "cat --version | head -1", "out.txt", False),
]

NEEDS_REFERENCE = {"grep-l", "ls-R", "shuf", "xxd-p", "hexdump-C", "strings", "file-b", "column-t", "parallel-k", "uname-a", "id"}
# Programs whose own write errors decide the result; for a pipe, the case names the program that writes.
PROGRAMS = {"sponge": ["sponge", "sort"], "parallel-k": ["parallel", "seq"], "bash-printf": ["bash", "seq"], "exec-redirect": ["bash", "seq"]}


def forms_cases():
    out = []
    for cid, tool, cmd, setup, promise, url, ver, name, short in FORMS:
        checker = C.OutputEquals()
        if cid == "ssh-keygen-f":
            checker = C.OutputEquals(decode=key_ok)
        if cid in NEEDS_REFERENCE:
            base = {"strings": setup_files, "file-b": setup_files, "grep-l": setup_files, "ls-R": setup_files,
                    "column-t": lambda ctx: write(os.path.join(ctx.dir, "data.csv"), CSV_TEXT),
                    "shuf": lambda ctx: (write(os.path.join(ctx.dir, "data.txt"), TEXT), write(os.path.join(ctx.dir, "nums.txt"), NUMS)),
                    "parallel-k": lambda ctx: None, "uname-a": lambda ctx: None, "id": lambda ctx: None,
                    }.get(cid, lambda ctx: write(os.path.join(ctx.dir, "data.txt"), TEXT))
            setup = reference(base, cmd)
        for fault in (F.DevFull(), F.DiskFull(0) if short else F.DiskFull(SMALL)):
            if fault.id == "dev-full" and cid in ("ssh-keygen-f", "dd-of", "sort-o", "uniq-outfile", "sed-w", "sponge", "rsync-file"):
                # These write the named file themselves; /dev/full cannot be named in their place
                # without changing what the command does, so only the full disk is tested.
                continue
            cures = []
            if cid in ("perl-print", "7z-x-so", "mawk-print", "gawk-print", "strings", "parallel-k"):
                cures = [Cure("set -o pipefail; " + cmd.replace(" > {out}", " | cat > {out}"),
                              "set -o pipefail, and pipe through cat, which reports write errors")]
            out.append(Case("%s--%s" % (cid, fault.id), tool, "data", cmd, promise, url, fault, checker, setup, ver,
                            out=name, programs=PROGRAMS.get(cid), cures=cures))
    return out


def all_cases():
    return forms_cases()
