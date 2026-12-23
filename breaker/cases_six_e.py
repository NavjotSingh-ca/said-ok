"""Stage 6 cases, part 5: the everyday forms of common commands (sort -n, grep -c,
awk -F, git log > file, jq -r and so on), each writing to a full disk.

A form counts as its own command because a program can check errors on one code
path and not on another. Expected results are computed here in Python. Where
our expectation is wrong, the good runs fail and nothing is published.
"""

import base64
import gzip
import hashlib
import io
import json
import os
import subprocess
import tarfile
import zipfile
import zlib

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, lines_text, write
from cases_six import COREUTILS, CSV_ROWS, CSV_TEXT, SRC_TREE, setup_with

SMALL = 8192
LINES = TEXT.splitlines(keepends=True)
NUMS = b"".join(b"%d\n" % ((i * 7919) % 10007) for i in range(10000))
NUM_LINES = NUMS.splitlines(keepends=True)
WORDS = b"".join(b"%s\n" % w for w in [b"apple", b"banana", b"cherry", b"apple", b"date", b"banana"] * 2000)
JSONV = {"items": [{"id": i, "name": "item %d" % i, "tags": ["a", "b"]} for i in range(3000)]}
JSONB = json.dumps(JSONV).encode()
TSV = b"".join(b"%d\titem-%d\t%d\n" % (i, i, i * 3) for i in range(5000))


def uniq_c(lines):
    out, prev, n = [], None, 0
    for l in lines:
        if l == prev:
            n += 1
        else:
            if prev is not None:
                out.append(b"%7d %s" % (n, prev))
            prev, n = l, 1
    if prev is not None:
        out.append(b"%7d %s" % (n, prev))
    return b"".join(out)


def cksum_crc(data):
    """POSIX cksum: CRC-32 (polynomial 0x04C11DB7, not reflected) over the data and its length."""
    crc = 0
    table = []
    for i in range(256):
        c = i << 24
        for _ in range(8):
            c = ((c << 1) ^ 0x04C11DB7) if c & 0x80000000 else (c << 1)
        table.append(c & 0xFFFFFFFF)
    def feed(crc, b):
        for x in b:
            crc = ((crc << 8) & 0xFFFFFFFF) ^ table[((crc >> 24) ^ x) & 0xFF]
        return crc
    crc = feed(crc, data)
    n = len(data)
    lb = b""
    while n:
        lb += bytes([n & 0xFF])
        n >>= 8
    crc = feed(crc, lb)
    return (~crc) & 0xFFFFFFFF


T = text = lambda exp: setup_with({"data.txt": TEXT}, exp)
N = lambda exp: setup_with({"nums.txt": NUMS}, exp)
W = lambda exp: setup_with({"words.txt": WORDS}, exp)
J = lambda exp: setup_with({"data.json": JSONB}, exp)
CS = lambda exp: setup_with({"data.csv": CSV_TEXT}, exp)
TS = lambda exp: setup_with({"data.tsv": TSV}, exp)

GREP = "https://www.gnu.org/software/grep/manual/grep.html"
SED = "https://www.gnu.org/software/sed/manual/sed.html"
GAWK = "https://www.gnu.org/software/gawk/manual/gawk.html"
JQ = "https://jqlang.org/manual/"

FORMS = [
    # id, tool, command, setup, promise, url, version, out
    ("sort-n", "sort", "sort -n nums.txt > {out}", N(b"".join(sorted(NUM_LINES, key=int))),
     "sort -n writes the lines in number order.", COREUTILS + "sort-invocation.html", "sort --version | head -1", "out.txt"),
    ("sort-u", "sort", "sort -u words.txt > {out}", W(b"".join(sorted(set(WORDS.splitlines(keepends=True))))),
     "sort -u writes each different line once, sorted.", COREUTILS + "sort-invocation.html", "sort --version | head -1", "out.txt"),
    ("sort-t-k", "sort", "sort -t, -k3,3n data.csv > {out}", CS(None),
     "sort -k sorts the lines by the chosen field.", COREUTILS + "sort-invocation.html", "sort --version | head -1", "out.csv"),
    ("uniq-c", "uniq", "uniq -c words.txt > {out}", W(uniq_c(WORDS.splitlines(keepends=True))),
     "uniq -c writes each line with how many times it repeats.", COREUTILS + "uniq-invocation.html", "uniq --version | head -1", "out.txt"),
    ("wc-c", "wc", "wc -c < data.txt > {out}", T(b"%d\n" % len(TEXT)),
     "wc -c prints the number of bytes.", COREUTILS + "wc-invocation.html", "wc --version | head -1", "out.txt"),
    ("cksum", "cksum", "cksum < data.txt > {out}", T(b"%d %d\n" % (cksum_crc(TEXT), len(TEXT))),
     "cksum prints the checksum and size of its input.", COREUTILS + "cksum-invocation.html", "cksum --version | head -1", "out.txt"),
    ("head-c", "head", "head -c 100000 data.txt > {out}", T(TEXT[:100000]),
     "head -c prints the first bytes of the file.", COREUTILS + "head-invocation.html", "head --version | head -1", "out.txt"),
    ("tail-c", "tail", "tail -c 100000 data.txt > {out}", T(TEXT[-100000:]),
     "tail -c prints the last bytes of the file.", COREUTILS + "tail-invocation.html", "tail --version | head -1", "out.txt"),
    ("cut-c", "cut", "cut -c1-11 data.txt > {out}", T(b"".join(l[:11] + b"\n" for l in TEXT.splitlines())),
     "cut -c prints the chosen characters of each line.", COREUTILS + "cut-invocation.html", "cut --version | head -1", "out.txt"),
    ("cut-tab", "cut", "cut -f2 data.tsv > {out}", TS(b"".join(l.split(b"\t")[1] + b"\n" for l in TSV.splitlines())),
     "cut -f prints the chosen tab-separated field.", COREUTILS + "cut-invocation.html", "cut --version | head -1", "out.txt"),
    ("tr-s", "tr", "tr -s ' ' < data.txt > {out}", T(TEXT),
     "tr -s squeezes repeated characters.", COREUTILS + "tr-invocation.html", "tr --version | head -1", "out.txt"),
    ("pr-t", "pr", "pr -t -2 data.txt > {out}", T(None),
     "pr writes the file arranged in columns.", COREUTILS + "pr-invocation.html", "pr --version | head -1", "out.txt"),
    ("numfmt", "numfmt", "numfmt --to=iec < nums.txt > {out}", N(None),
     "numfmt writes the numbers in the new format.", COREUTILS + "numfmt-invocation.html", "numfmt --version | head -1", "out.txt"),
    ("fmt", "fmt", "fmt -w 40 data.txt > {out}", T(None),
     "fmt writes the text with lines filled to the width.", COREUTILS + "fmt-invocation.html", "fmt --version | head -1", "out.txt"),
    ("grep-c", "grep", "grep -c fox data.txt > {out}", T(b"5000\n"),
     "grep -c prints the number of lines that match.", GREP, "grep --version | head -1", "out.txt"),
    ("grep-v", "grep", "grep -v zebra data.txt > {out}", T(TEXT),
     "grep -v prints the lines that do not match.", GREP, "grep --version | head -1", "out.txt"),
    ("grep-o", "grep", "grep -o 'line [0-9]*' data.txt > {out}", T(b"".join(l.split(b" the")[0] + b"\n" for l in TEXT.splitlines())),
     "grep -o prints each matching part on its own line.", GREP, "grep --version | head -1", "out.txt"),
    ("grep-E", "grep", "grep -E 'fox|dog' data.txt > {out}", T(TEXT),
     "grep -E prints the lines that match the extended pattern.", GREP, "grep --version | head -1", "out.txt"),
    ("grep-r", "grep", "grep -rh fox src > {out}", None,
     "grep -r searches every file under the folder.", GREP, "grep --version | head -1", "out.txt"),
    ("sed-n", "sed", "sed -n '1000,3000p' data.txt > {out}", T(b"".join(LINES[999:3000])),
     "sed -n with p prints the chosen lines.", SED, "sed --version | head -1", "out.txt"),
    ("sed-E", "sed", "sed -E 's/(quick) (brown)/\\2 \\1/' data.txt > {out}", T(TEXT.replace(b"quick brown", b"brown quick")),
     "sed -E edits with an extended pattern.", SED, "sed --version | head -1", "out.txt"),
    ("awk-F", "awk", "awk -F, '{print $2}' data.csv > {out}", CS(b"".join(l.split(b",")[1] + b"\n" for l in CSV_TEXT.splitlines())),
     "awk -F prints the chosen field, split at commas.", GAWK, "awk --version | head -1", "out.txt"),
    ("awk-sum", "awk", "awk -F, 'NR > 1 {s += $3} END {print s}' data.csv > {out}", CS(b"%d\n" % sum(r[2] for r in CSV_ROWS)),
     "awk prints the sum of the column.", GAWK, "awk --version | head -1", "out.txt"),
    ("awk-printf", "awk", "awk '{printf \"%s;%s\\n\", $2, $1}' data.txt > {out}",
     T(b"".join(l.split()[1] + b";" + l.split()[0] + b"\n" for l in TEXT.splitlines())),
     "awk printf writes each formatted line.", GAWK, "awk --version | head -1", "out.txt"),
    ("jq-r", "jq", "jq -r '.items[].name' data.json > {out}", J(b"".join(b"item %d\n" % i for i in range(3000))),
     "jq -r writes the chosen strings, one per line.", JQ, "jq --version", "out.txt"),
    ("jq-c", "jq", "jq -c '.items[]' data.json > {out}",
     J(b"".join(json.dumps(x, separators=(",", ":")).encode() + b"\n" for x in JSONV["items"])),
     "jq -c writes each value on one line.", JQ, "jq --version", "out.txt"),
    ("jq-length", "jq", "jq '.items | length' data.json > {out}", J(b"3000\n"),
     "jq prints the result of the filter.", JQ, "jq --version", "out.txt"),
    ("python3-m-json-tool-compact", "python3", "python3 -m json.tool --compact data.json > {out}",
     J(json.dumps(JSONV, separators=(",", ":")).encode() + b"\n"),
     "json.tool --compact writes the JSON on one line.", "https://docs.python.org/3/library/json.html#module-json.tool", "python3 --version", "out.json"),
    ("python3-m-base64", "python3", "python3 -m base64 -e data.txt > {out}", T(base64.encodebytes(TEXT)),
     "python -m base64 -e writes the encoded file.", "https://docs.python.org/3/library/base64.html", "python3 --version", "out.txt"),
    ("python3-m-gzip", "python3", "python3 -m gzip {file}", None,
     "python -m gzip writes data.txt.gz.", "https://docs.python.org/3/library/gzip.html#command-line-interface", "python3 --version", "data.txt.gz"),
    ("node-p", "node", "node -p \"Array.from({length: 20000}, (_, i) => i).join('\\n')\" > {out}",
     setup_with({}, "\n".join(str(i) for i in range(20000)).encode() + b"\n"),
     "node -p prints the value of the expression.", "https://nodejs.org/api/cli.html#-p---print-script", "node --version", "out.txt"),
    ("perl-ne", "perl", "perl -ne 'print if /fox/' data.txt > {out}", T(TEXT),
     "perl -n prints the lines the program chooses.", "https://perldoc.perl.org/perlrun#-n", "perl -e 'print $^V'", "out.txt"),
    ("ruby-pe", "ruby", "ruby -pe '$_.sub!(\"fox\", \"cat\")' data.txt > {out}", T(TEXT.replace(b"fox", b"cat")),
     "ruby -p prints every line after the edit.", "https://docs.ruby-lang.org/en/master/ruby/options_md.html", "ruby --version", "out.txt"),
    ("sqlite3-csv-query", "sqlite3", "sqlite3 -csv data.db 'select id, name from items order by id' > {out}", None,
     "sqlite3 prints the query result as CSV.", "https://sqlite.org/cli.html", "sqlite3 --version", "out.csv"),
    ("gzip-dc", "gzip", "gzip -dc data.txt.gz > {out}", setup_with({"data.txt.gz": gzip.compress(TEXT)}, TEXT),
     "gzip -dc writes the uncompressed data.", "https://www.gnu.org/software/gzip/manual/gzip.html", "gzip --version | head -1", "out.txt"),
    ("tar-tf", "tar", "tar -tf src.tar > {out}", None,
     "tar -t lists the files in the archive.", "https://www.gnu.org/software/tar/manual/html_node/list.html", "tar --version | head -1", "list.txt"),
    ("tar-xOf", "tar", "tar -xOf src.tar > {out}", None,
     "tar -xO writes the files' contents to standard output.", "https://www.gnu.org/software/tar/manual/html_node/Writing-to-Standard-Output.html", "tar --version | head -1", "out.txt"),
    ("unzip-p", "unzip", "unzip -p src.zip > {out}", None,
     "unzip -p writes the files' contents to standard output.", "https://linux.die.net/man/1/unzip", "unzip -v | head -1", "out.txt"),
    ("zip-stdout", "zip", "zip -q -r - src > {out}", None,
     "zip - writes the archive to standard output.", "https://linux.die.net/man/1/zip", "zip -v | head -2 | tail -1", "src.zip"),
    ("git-log", "git", "git -C repo log --format='%H %s' > {out}", None,
     "git log prints the commits.", "https://git-scm.com/docs/git-log", "git --version", "log.txt"),
    ("git-show", "git", "git -C repo show HEAD:src/part00.txt > {out}", None,
     "git show prints the file as it is in the commit.", "https://git-scm.com/docs/git-show", "git --version", "out.txt"),
    ("git-ls-files", "git", "git -C repo ls-files > {out}", None,
     "git ls-files lists the tracked files.", "https://git-scm.com/docs/git-ls-files", "git --version", "files.txt"),
    ("git-format-patch", "git", "git -C repo format-patch --stdout HEAD~1 > {out}", None,
     "git format-patch --stdout writes the patch.", "https://git-scm.com/docs/git-format-patch", "git --version", "change.patch"),
    ("git-diff", "git", "git -C repo diff HEAD~1 > {out}", None,
     "git diff writes the changes.", "https://git-scm.com/docs/git-diff", "git --version", "change.diff"),
    ("diff-u", "diff", "diff -u a.txt b.txt > {out}; test $? -le 1", None,
     "diff -u writes the differences (exit 1 means the files differ, which is expected here).", "https://www.gnu.org/software/diffutils/manual/html_node/Invoking-diff.html", "diff --version | head -1", "out.diff"),
    ("cmp-l", "cmp", "cmp -l a.txt b.txt > {out}; test $? -le 1", None,
     "cmp -l lists every byte that differs.", "https://www.gnu.org/software/diffutils/manual/html_node/Invoking-cmp.html", "cmp --version | head -1", "out.txt"),
    ("ls-l", "ls", "ls -l --time-style=+ files > {out}", None,
     "ls -l lists the folder's entries in long form.", COREUTILS + "ls-invocation.html", "ls --version | head -1", "list.txt"),
    ("find-print", "find", "find files -type f > {out}", None,
     "find prints the paths it finds.", "https://www.gnu.org/software/findutils/manual/html_mono/find.html", "find --version | head -1", "list.txt"),
    ("du-a", "du", "du -a --apparent-size -b files > {out}", None,
     "du -a lists the size of every file.", COREUTILS + "du-invocation.html", "du --version | head -1", "sizes.txt"),
    ("stat-c", "stat", "stat -c '%n %s' files/* > {out}", None,
     "stat -c prints the chosen details of each file.", COREUTILS + "stat-invocation.html", "stat --version | head -1", "stat.txt"),
    ("md5sum-many", "md5sum", "md5sum files/* > {out}", None,
     "md5sum prints the checksum of each file.", COREUTILS + "md5sum-invocation.html", "md5sum --version | head -1", "sums.txt"),
    ("sha256sum-many", "sha256sum", "sha256sum files/* > {out}", None,
     "sha256sum prints the checksum of each file.", COREUTILS + "sha2-utilities.html", "sha256sum --version | head -1", "sums.txt"),
    ("printenv", "printenv", "printenv BIG > {out}", None,
     "printenv prints the value of the variable.", COREUTILS + "printenv-invocation.html", "printenv --version | head -1", "out.txt"),
    ("date-many", "date", "seq 0 5000 | sed 's/^/@/' | date -u -f - +%s > {out}", setup_with({}, b"".join(b"%d\n" % i for i in range(5001))),
     "date -f prints each date from the list.", COREUTILS + "date-invocation.html", "date --version | head -1", "out.txt"),
    ("bc", "bc", "seq 1 5000 | sed 's/$/*3/' | bc > {out}", setup_with({}, b"".join(b"%d\n" % (i * 3) for i in range(1, 5001))),
     "bc prints the result of each line.", "https://www.gnu.org/software/bc/manual/html_mono/bc.html", "bc --version | head -1", "out.txt"),
]

FILES = {"f%04d.txt" % i: (lines_text(5, "f%04d" % i)) for i in range(600)}


def setup_files(ctx):
    for n, d in FILES.items():
        write(os.path.join(ctx.dir, "files", n), d)


def setup_tar_zip(kind):
    def s(ctx):
        for rel, data in SRC_TREE.items():
            write(os.path.join(ctx.dir, rel), data)
        if kind == "tar":
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w") as t:
                for rel, data in sorted(SRC_TREE.items()):
                    info = tarfile.TarInfo(rel)
                    info.size = len(data)
                    t.addfile(info, io.BytesIO(data))
            write(os.path.join(ctx.dir, "src.tar"), buf.getvalue())
        elif kind == "zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for rel, data in sorted(SRC_TREE.items()):
                    z.writestr(rel, data)
            write(os.path.join(ctx.dir, "src.zip"), buf.getvalue())
    return s


def setup_repo2(ctx):
    repo = os.path.join(ctx.dir, "repo")
    env = dict(os.environ, HOME=ctx.dir, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    for rel, data in SRC_TREE.items():
        write(os.path.join(repo, rel), data)
    run = lambda *a: subprocess.run(["git", *a], cwd=repo, env=env, check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    run("add", ".")
    run("commit", "-q", "-m", "first")
    for i in range(40):
        p = os.path.join(repo, "src", "part%02d.txt" % (i % 12))
        with open(p, "ab") as f:
            f.write(lines_text(30, "change%02d" % i))
        run("commit", "-q", "-am", "change %d" % i)
    ctx.env = {"HOME": ctx.dir, "GIT_CONFIG_NOSYSTEM": "1"}


def reference(case_setup, command):
    """A setup that first makes the expected output by running the command with no fault."""
    def setup(ctx):
        case_setup(ctx)
        ref_dir = ctx.dir.rstrip("/") + ".ref"
        os.mkdir(ref_dir)
        try:
            for name in os.listdir(ctx.dir):
                src = os.path.join(ctx.dir, name)
                dst = os.path.join(ref_dir, name)
                if os.path.isdir(src):
                    subprocess.run(["cp", "-a", src, dst], check=True)
                else:
                    subprocess.run(["cp", "-a", src, dst], check=True)
            out = os.path.join(ref_dir, "reference.out")
            env = dict(os.environ, **(getattr(ctx, "env", None) or {}))
            r = subprocess.run(["bash", "-c", command.replace("{out}", out)], cwd=ref_dir, env=env, capture_output=True)
            if r.returncode != 0:
                raise RuntimeError("reference run failed: %s" % r.stderr.decode()[-300:])
            with open(out, "rb") as f:
                ctx.expected = f.read()
            ctx.notes["reference"] = "expected output made by the same command with no fault (sha256 %s)" % hashlib.sha256(ctx.expected).hexdigest()[:16]
        finally:
            import core
            core.remove_run_dir(ref_dir, os.path.dirname(ctx.dir))
    return setup


def forms_cases():
    out = []
    for cid, tool, cmd, setup, promise, url, ver, name in FORMS:
        checker = C.OutputEquals()
        programs = None
        base = setup
        if cid == "grep-r":
            base = lambda ctx: [write(os.path.join(ctx.dir, r), d) for r, d in SRC_TREE.items()]
            setup = reference(base, cmd)
        elif cid in ("tar-tf", "tar-xOf"):
            setup = reference(setup_tar_zip("tar"), cmd)
        elif cid == "unzip-p":
            setup = reference(setup_tar_zip("zip"), cmd)
        elif cid == "zip-stdout":
            def s_src(ctx):
                for r, d in SRC_TREE.items():
                    write(os.path.join(ctx.dir, r), d)
                canon = b"".join(n.encode() + b"\0" + hashlib.sha256(d).hexdigest().encode() + b"\n" for n, d in sorted(SRC_TREE.items()))
                ctx.expected = canon
            setup = s_src

            def read_zip(b):
                z = zipfile.ZipFile(io.BytesIO(b))
                files = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
                return b"".join(n.encode() + b"\0" + hashlib.sha256(d).hexdigest().encode() + b"\n" for n, d in sorted(files.items()))
            checker = C.OutputEquals(decode=read_zip)
        elif tool == "git":
            if cid == "git-bundle":
                setup = reference(setup_repo2, cmd)
            else:
                setup = reference(setup_repo2, cmd)
        elif cid in ("diff-u", "cmp-l"):
            b2 = TEXT.replace(b"lazy", b"sleepy")
            setup = reference(lambda ctx: (write(os.path.join(ctx.dir, "a.txt"), TEXT), write(os.path.join(ctx.dir, "b.txt"), b2)), cmd)
            programs = [tool]
        elif cid in ("ls-l", "find-print", "du-a", "stat-c", "md5sum-many", "sha256sum-many"):
            setup = reference(setup_files, cmd)
        elif cid == "printenv":
            big = "x" * 100000

            def s_env(ctx, big=big):
                ctx.env = {"BIG": big}
                ctx.expected = big.encode() + b"\n"
            setup = s_env
        elif cid == "python3-m-gzip":
            def s_gz(ctx):
                write(os.path.join(ctx.dir, "data.txt"), TEXT)
                ctx.vars["file"] = "data.txt"
                ctx.expected = TEXT
            setup = s_gz
            checker = C.OutputEquals(decode=gzip.decompress)
        elif cid == "sqlite3-csv-query":
            def s_db(ctx):
                import sqlite3
                db = sqlite3.connect(os.path.join(ctx.dir, "data.db"))
                db.execute("create table items (id integer primary key, name text)")
                db.executemany("insert into items values (?, ?)", [(i, "item %d" % i) for i in range(5000)])
                db.commit()
                db.close()
                ctx.expected = b"".join(b"%d,\"item %d\"\n" % (i, i) for i in range(5000))
            setup = s_db
        elif setup is not None and cid in ("sort-t-k", "pr-t", "numfmt", "fmt"):
            setup = reference(setup, cmd)
        elif cid in ("date-many", "bc"):
            programs = [tool, "seq", "sed"]
        # Short outputs fit in the 8 KiB left on a nearly full disk, so for them the disk is full.
        small_out = cid in ("sort-u", "wc-c", "cksum", "grep-c", "awk-sum", "jq-length", "tar-tf",
                            "git-log", "git-ls-files", "git-format-patch", "git-diff", "git-show")
        for fault in (F.DevFull(), F.DiskFull(0) if small_out else F.DiskFull(SMALL)):
            if cid == "python3-m-gzip" and fault.id == "dev-full":
                continue
            cures = []
            if cid in ("node-p", "unzip-p", "sqlite3-csv-query"):
                cures = [Cure("set -o pipefail; " + cmd.replace(" > {out}", " | cat > {out}"),
                              "set -o pipefail, and pipe through cat, which reports write errors")]
            c = Case("%s--%s" % (cid, fault.id), tool, "data" if tool not in ("git", "tar", "zip", "unzip", "gzip") else "archives",
                     cmd, promise, url, fault, checker, setup, ver, out=name, programs=programs, cures=cures)
            if cid == "python3-m-gzip":
                c.fault = InPlaceOut(SMALL)
            out.append(c)
    return out


class InPlaceOut(F.DiskFull):
    """The input lives on a small, nearly full disk; the program writes its output beside it."""

    def apply(self, ctx):
        super().apply(ctx)
        src = os.path.join(ctx.dir, "data.txt")
        dst = os.path.join(ctx.small_dir, "data.txt")
        data = open(src, "rb").read()
        os.unlink(ctx.filler)
        with open(ctx.filler, "wb") as f:
            try:
                while True:
                    f.write(b"\0" * 65536)
                    f.flush()
            except OSError:
                pass
        os.truncate(ctx.filler, max(0, os.path.getsize(ctx.filler) - len(data) - self.free))
        with open(dst, "wb") as f:
            f.write(data)
        os.unlink(src)
        ctx.vars["file"] = dst
        ctx.vars["out"] = os.path.join(ctx.small_dir, "data.txt.gz")


ALL_PARTS = [forms_cases]


def all_cases():
    out = []
    for f in ALL_PARTS:
        out.extend(f())
    return out
