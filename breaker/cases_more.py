"""Stage 3 cases: more commands with the faults of stage 2, plus damaged input,
read-only folders, compiled and scripted languages, and more shell forms.

The checker never uses the tested tool. Expected outputs are computed here,
in Python, from the same input.
"""

import base64
import bz2
import gzip
import io
import lzma
import os
import shutil
import subprocess
import tarfile
import zipfile

import checkers as C
import faults as F
from cases import (TEXT, Case, Cure, expect, lines_text, logs_with_old_archive, missing,
                   remove_input, serve_file, serve_targz, setup_logs, setup_text, setup_tree,
                   write)
from server import Plan

LINES = TEXT.splitlines(keepends=True)
COREUTILS = "https://www.gnu.org/software/coreutils/manual/html_node/"


def lines_map(fn):
    return b"".join(fn(l) for l in LINES)


# ---------------------------------------------------------------- tools that read data.txt and write

WRITERS = [
    # id, tool, command, expected bytes, promise, url, version
    ("cat", "cat", "cat data.txt > {out}", TEXT,
     "cat copies the file to standard output.", COREUTILS + "cat-invocation.html", "cat --version | head -1"),
    ("sed", "sed", "sed 's/fox/cat/' data.txt > {out}", TEXT.replace(b"fox", b"cat"),
     "sed writes the edited text to standard output.", "https://www.gnu.org/software/sed/manual/sed.html", "sed --version | head -1"),
    ("awk", "awk", "awk '{print $1, $2}' data.txt > {out}",
     lines_map(lambda l: b" ".join(l.split()[:2]) + b"\n"),
     "awk prints the chosen fields of each line.", "https://www.gnu.org/software/gawk/manual/gawk.html", "awk --version | head -1"),
    ("grep", "grep", "grep fox data.txt > {out}", TEXT,
     "grep prints the lines that match.", "https://www.gnu.org/software/grep/manual/grep.html", "grep --version | head -1"),
    ("cut", "cut", "cut -d' ' -f2 data.txt > {out}", lines_map(lambda l: l.split(b" ")[1] + b"\n"),
     "cut prints the chosen field of each line.", COREUTILS + "cut-invocation.html", "cut --version | head -1"),
    ("tr", "tr", "tr a-z A-Z < data.txt > {out}", TEXT.upper(),
     "tr writes the translated text to standard output.", COREUTILS + "tr-invocation.html", "tr --version | head -1"),
    ("head", "head", "head -n 4000 data.txt > {out}", b"".join(LINES[:4000]),
     "head prints the first lines of the file.", COREUTILS + "head-invocation.html", "head --version | head -1"),
    ("tail", "tail", "tail -n 4000 data.txt > {out}", b"".join(LINES[-4000:]),
     "tail prints the last lines of the file.", COREUTILS + "tail-invocation.html", "tail --version | head -1"),
    ("uniq", "uniq", "uniq data.txt > {out}", TEXT,
     "uniq writes the lines, with repeated lines merged.", COREUTILS + "uniq-invocation.html", "uniq --version | head -1"),
    ("base64", "base64", "base64 data.txt > {out}", base64.encodebytes(TEXT),
     "base64 writes the encoded file to standard output.", COREUTILS + "base64-invocation.html", "base64 --version | head -1"),
    ("tee", "tee", "tee {out} < data.txt > /dev/null", TEXT,
     "tee copies its input to the named file.", COREUTILS + "tee-invocation.html", "tee --version | head -1"),
    ("iconv", "iconv", "iconv -f UTF-8 -t ISO-8859-1 data.txt > {out}", TEXT,
     "iconv writes the text converted to the new encoding.", "https://man7.org/linux/man-pages/man1/iconv.1.html", "iconv --version | head -1"),
    ("paste", "paste", "paste -d, data.txt data.txt > {out}",
     b"".join(l[:-1] + b"," + l for l in LINES),
     "paste joins the lines of the files side by side.", COREUTILS + "paste-invocation.html", "paste --version | head -1"),
    ("dd", "dd", "dd if=data.txt of={out} status=none", TEXT,
     "dd copies the input file to the output file.", COREUTILS + "dd-invocation.html", "dd --version | head -1"),
    ("xxd", "xxd", "xxd -p data.txt > {out}",
     b"".join(TEXT.hex().encode()[i:i + 60] + b"\n" for i in range(0, len(TEXT) * 2, 60)),
     "xxd -p writes the file as plain hex.", "https://manpages.ubuntu.com/manpages/noble/man1/xxd.1.html", "xxd -v 2>&1 | head -1"),
    ("perl-pe", "perl", "perl -pe 's/fox/cat/' data.txt > {out}", TEXT.replace(b"fox", b"cat"),
     "perl -p prints every line after the edit.", "https://perldoc.perl.org/perlrun#-p", "perl -e 'print $^V'"),
    ("python3-json-tool", "python3", "python3 -m json.tool data.json > {out}", None,
     "json.tool prints the JSON file, formatted.", "https://docs.python.org/3/library/json.html#module-json.tool", "python3 --version"),
]

COMPRESSORS = [
    ("xz-c", "xz", "xz -c data.txt > {out}", lzma.decompress, "xz -c writes the compressed data to standard output.",
     "https://man7.org/linux/man-pages/man1/xz.1.html", "xz --version | head -1", "data.txt.xz"),
    ("bzip2-c", "bzip2", "bzip2 -c data.txt > {out}", bz2.decompress, "bzip2 -c writes the compressed data to standard output.",
     "https://sourceware.org/bzip2/manual/manual.html", "bzip2 --version 2>&1 | head -1", "data.txt.bz2"),
    ("pigz-c", "pigz", "pigz -c data.txt > {out}", gzip.decompress, "pigz -c writes the compressed data to standard output.",
     "https://zlib.net/pigz/pigz.pdf", "pigz --version 2>&1", "data.txt.gz"),
    ("gunzip-c", "gunzip", "gunzip -c data.txt.gz > {out}", None, "gunzip -c writes the uncompressed data to standard output.",
     "https://www.gnu.org/software/gzip/manual/gzip.html", "gunzip --version | head -1", "data.txt"),
]


import hashlib
# Text that does not compress well, so compressed output is bigger than the free space.
NOISY = b"".join(hashlib.sha256(b"%d" % i).hexdigest().encode() + b"\n" for i in range(5000))


def setup_noisy(ctx):
    write(os.path.join(ctx.dir, "data.txt"), NOISY)
    ctx.expected = NOISY


def setup_many_files(ctx):
    d = os.path.join(ctx.dir, "files")
    os.mkdir(d)
    names = ["f%05d.txt" % i for i in range(5000)]
    for name in names:
        open(os.path.join(d, name), "wb").close()
    ctx.expected = "".join(n + "\n" for n in sorted(names)).encode()


def setup_json_file(ctx):
    import json
    value = {"items": [{"id": i, "name": "item %d" % i} for i in range(3000)]}
    write(os.path.join(ctx.dir, "data.json"), json.dumps(value).encode())
    ctx.expected_value = value


def setup_gz_input(ctx):
    write(os.path.join(ctx.dir, "data.txt.gz"), gzip.compress(TEXT))
    ctx.expected = TEXT


def writer_cases():
    out = []
    for cid, tool, cmd, expected, promise, url, ver in WRITERS:
        for fault, fid in ((F.DevFull(), "dev-full"), (F.DiskFull(8192), "disk-full-middle")):
            if cid == "python3-json-tool":
                setup, checker = setup_json_file, C.JsonEquals()
            else:
                setup, checker = (lambda e: (lambda ctx: (setup_text(ctx), setattr(ctx, "expected", e))))(expected), C.OutputEquals()
            cures = []
            if cid in ("awk", "grep"):
                # BusyBox awk and grep do not report write errors; BusyBox cat does.
                cures = [Cure(cmd.replace(" > {out}", " | cat > {out}"), "pipe through cat, which reports write errors")]
            out.append(Case("%s--%s" % (cid, fid), tool, "data", cmd, promise, url, fault, checker,
                            setup, ver, out="out.txt", cures=cures))
    for fault, fid in ((F.DevFull(), "dev-full"), (F.DiskFull(8192), "disk-full-middle")):
        out.append(Case("ls-1--%s" % fid, "ls", "data", "ls -1 files > {out}",
                        "ls lists the folder's entries on standard output.", COREUTILS + "ls-invocation.html",
                        fault, C.OutputEquals(), setup_many_files, "ls --version 2>&1 | head -1", out="list.txt",
                        cures=[Cure("ls -1 files | cat > {out}", "pipe through cat, which reports write errors")]))
    for cid, tool, cmd, decode, promise, url, ver, name in COMPRESSORS:
        setup = setup_gz_input if cid == "gunzip-c" else setup_noisy
        for fault, fid in ((F.DevFull(), "dev-full"), (F.DiskFull(8192), "disk-full-middle")):
            out.append(Case("%s--%s" % (cid, fid), tool, "archives", cmd, promise, url, fault,
                            C.OutputEquals(decode=decode), setup, ver, out=name))
    return out


# ---------------------------------------------------------------- damaged input

def damaged_cases():
    out = []
    gz_cmds = [
        ("gunzip-c", "gunzip", "gunzip -c data.txt.gz > {out}", "gunzip -c writes the uncompressed data to standard output.",
         "https://www.gnu.org/software/gzip/manual/gzip.html", "gunzip --version | head -1"),
        ("zcat-pipe-sort", "bash pipe", "zcat data.txt.gz | sort > {out}", "The pipeline writes the sorted lines of the archive's text.",
         "https://www.gnu.org/software/bash/manual/html_node/Pipelines.html", "bash --version | head -1; zcat --version | head -1"),
    ]
    for cid, tool, cmd, promise, url, ver in gz_cmds:
        for how in ("cut", "byte"):
            fault = F.InputDamaged("data.txt.gz", how)
            cures = []
            if cid == "zcat-pipe-sort":
                cures = [Cure("set -o pipefail; zcat data.txt.gz | sort > {out}", "set -o pipefail")]
            out.append(Case("%s--%s" % (cid, fault.id), tool, "archives", cmd, promise, url, fault,
                            C.OutputEquals(), setup_gz_input, ver, out="out.txt", cures=cures,
                            programs=["gunzip"] if cid == "gunzip-c" else ["bash", "zcat", "sort"]))
    # archives and JSON with damaged input
    def setup_targz_file(ctx):
        buf = io.BytesIO()
        ctx.tree = {}
        with tarfile.open(fileobj=buf, mode="w:gz") as t:
            for i in range(10):
                rel = "pkg/file%02d.txt" % i
                data = lines_text(300, "file%02d" % i)
                info = tarfile.TarInfo(rel)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
                ctx.tree[rel] = data
        write(os.path.join(ctx.dir, "pkg.tar.gz"), buf.getvalue())

    def setup_zip_file(ctx):
        buf = io.BytesIO()
        ctx.tree = {}
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i in range(10):
                rel = "pkg/file%02d.txt" % i
                data = lines_text(300, "file%02d" % i)
                z.writestr(rel, data)
                ctx.tree[rel] = data
        write(os.path.join(ctx.dir, "pkg.zip"), buf.getvalue())

    for how in ("cut", "byte"):
        f1 = F.InputDamaged("pkg.tar.gz", how)
        out.append(Case("tar-xzf--" + f1.id, "tar", "archives", "tar -xzf pkg.tar.gz",
                        "tar -x extracts every file from the archive.",
                        "https://www.gnu.org/software/tar/manual/html_node/extract.html",
                        f1, C.TreeEquals(), setup_targz_file, "tar --version | head -1"))
        f2 = F.InputDamaged("pkg.zip", how)
        out.append(Case("unzip--" + f2.id, "unzip", "archives", "unzip -q pkg.zip",
                        "unzip extracts every file from the archive.",
                        "https://linux.die.net/man/1/unzip",
                        f2, C.TreeEquals(), setup_zip_file, "unzip -v | head -1"))
        f3 = F.InputDamaged("data.json", how)
        out.append(Case("jq--" + f3.id, "jq", "data", "jq . data.json > {out}",
                        "jq writes the result of the filter to standard output.", "https://jqlang.org/manual/",
                        f3, C.JsonEquals(), setup_json_file, "jq --version", out="out.json"))
    return out


# ---------------------------------------------------------------- copies and extraction onto a full disk

class DirTreeEquals(C.TreeEquals):
    """Files under ctx.vars['outdir'] (or the run folder) equal ctx.tree."""

    def __init__(self, sub=""):
        self.sub = sub

    def __call__(self, ctx, run):
        base = ctx.vars.get("outdir") or ctx.dir
        base = base if os.path.isabs(base) else os.path.join(ctx.dir, base)
        bad = []
        for rel, want in ctx.tree.items():
            p = os.path.join(base, self.sub, rel)
            try:
                with open(p, "rb") as f:
                    got = f.read()
            except OSError:
                bad.append(rel + " missing")
                continue
            if got != want:
                bad.append(rel + " different")
        if bad:
            return False, "%d of %d files wrong, first: %s" % (len(bad), len(ctx.tree), bad[0])
        return True, "all %d files are there with the right content" % len(ctx.tree)

    def damage(self, ctx):
        base = ctx.vars.get("outdir") or ctx.dir
        base = base if os.path.isabs(base) else os.path.join(ctx.dir, base)
        rel = sorted(ctx.tree)[len(ctx.tree) // 2]
        p = os.path.join(base, self.sub, rel)
        with open(p, "rb") as f:
            data = f.read()
        with open(p, "wb") as f:
            f.write(data[: len(data) // 2])


def with_outdir(setup):
    def s(ctx):
        setup(ctx)
        d = os.path.join(ctx.dir, "dest")
        os.mkdir(d)
        ctx.vars["outdir"] = d
    return s


def setup_tree_big(ctx):
    ctx.tree = {}
    for i in range(20):
        rel = "src/part%02d.txt" % i
        data = lines_text(400, "part%02d" % i)
        write(os.path.join(ctx.dir, rel), data)
        ctx.tree[rel] = data


def setup_git_repo(ctx):
    """A small local git repository to clone (made with Python's subprocess git, outside the test)."""
    setup_tree_big(ctx)
    repo = os.path.join(ctx.dir, "repo")
    os.mkdir(repo)
    for rel, data in ctx.tree.items():
        write(os.path.join(repo, rel), data)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "files"]):
        subprocess.run(["git", "-C", repo] + args, check=True, env=env, capture_output=True)
    # the tree for checking: the files, as they appear in the clone
    ctx.tree = {rel: d for rel, d in ctx.tree.items()}


class DiskFullDir(F.DiskFull):
    """Like DiskFull, but the output is a folder on the small disk."""

    def apply(self, ctx):
        base = os.path.join(F.SMALL_DISK, ctx.token)
        os.mkdir(base)
        ctx.small_dir = base
        ctx.vars["outdir"] = base
        ctx.vars["out"] = os.path.join(base, os.path.basename(ctx.vars["out"]))
        filler = os.path.join(F.SMALL_DISK, ctx.token + ".fill")
        ctx.filler = filler
        with open(filler, "wb") as f:
            try:
                while True:
                    f.write(b"\0" * 65536)
                    f.flush()
            except OSError:
                pass
        size = os.path.getsize(filler)
        os.truncate(filler, max(0, size - self.free))
        st = os.statvfs(F.SMALL_DISK)
        ctx.notes["free_bytes_before_run"] = st.f_bavail * st.f_frsize


def copy_cases():
    out = []
    disk = lambda: DiskFullDir(16384)
    out.append(Case("cp-r--disk-full-middle", "cp", "archives", "cp -r src {outdir}/",
                    "cp -r copies the folder and everything in it.", COREUTILS + "cp-invocation.html",
                    disk(), DirTreeEquals(), with_outdir(setup_tree_big), "cp --version | head -1"))
    out.append(Case("rsync-a--disk-full-middle", "rsync", "archives", "rsync -a src {outdir}/",
                    "rsync -a copies the folder and everything in it.", "https://download.samba.org/pub/rsync/rsync.1",
                    disk(), DirTreeEquals(), with_outdir(setup_tree_big), "rsync --version | head -1"))
    out.append(Case("tar-xzf--disk-full-middle", "tar", "archives", "tar -xzf pkg.tar.gz -C {outdir}",
                    "tar -x extracts every file from the archive.", "https://www.gnu.org/software/tar/manual/html_node/extract.html",
                    disk(), DirTreeEquals(), with_outdir(lambda ctx: _targz_input(ctx)), "tar --version | head -1"))
    out.append(Case("unzip--disk-full-middle", "unzip", "archives", "unzip -q pkg.zip -d {outdir}",
                    "unzip extracts every file from the archive.", "https://linux.die.net/man/1/unzip",
                    disk(), DirTreeEquals(), with_outdir(lambda ctx: _zip_input(ctx)), "unzip -v | head -1"))
    out.append(Case("7z-x--disk-full-middle", "7z", "archives", "7z x -bd -y -o{outdir} pkg.zip",
                    "7z x extracts every file from the archive.", "https://7-zip.opensource.jp/chm/cmdline/commands/extract_full.htm",
                    disk(), DirTreeEquals(), with_outdir(lambda ctx: _zip_input(ctx)), "7z | head -2 | tail -1"))
    out.append(Case("git-clone-local--disk-full-middle", "git", "downloads", "git clone -q repo {outdir}/clone",
                    "git clone copies the repository into a new folder.", "https://git-scm.com/docs/git-clone",
                    disk(), DirTreeEquals(sub="clone"), with_outdir(setup_git_repo), "git --version"))
    out.append(Case("zip-r--disk-full-middle", "zip", "archives", "zip -qr {out} src",
                    "zip -r creates an archive with the folder and everything in it.", "https://linux.die.net/man/1/zip",
                    F.DiskFull(16384), ZipHolds(), setup_tree_big, "zip -v | head -2 | tail -1", out="src.zip"))
    # read-only output folder
    for cid, tool, cmd, setup, checker, ver, name in [
        ("cp", "cp", "cp data.txt {out}", setup_text, C.OutputEquals(), "cp --version | head -1", "copy.txt"),
        ("gzip-c", "gzip", "gzip -c data.txt > {out}", setup_text, C.OutputEquals(decode=C.gunzip), "gzip --version | head -1", "data.txt.gz"),
        ("sort-o", "sort", "sort data.txt -o {out}", lambda ctx: (setup_text(ctx), setattr(ctx, "expected", b"".join(sorted(LINES)))),
         C.OutputEquals(), "sort --version | head -1", "sorted.txt"),
        ("node-console-log", "node", "node -e \"for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')\" > {out}",
         expect(TEXT), C.OutputEquals(), "node --version", "out.txt"),
    ]:
        out.append(Case("%s--read-only-dir" % cid, tool, "archives" if tool != "node" else "languages", cmd,
                        "The output is written to the named file.", "https://www.gnu.org/software/bash/manual/html_node/Redirections.html",
                        F.ReadOnlyDir(), checker, setup, ver, out=name))
    return out


def _targz_input(ctx):
    buf = io.BytesIO()
    ctx.tree = {}
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for i in range(20):
            rel = "pkg/file%02d.txt" % i
            data = lines_text(400, "file%02d" % i)
            info = tarfile.TarInfo(rel)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
            ctx.tree[rel] = data
    write(os.path.join(ctx.dir, "pkg.tar.gz"), buf.getvalue())


def _zip_input(ctx):
    buf = io.BytesIO()
    ctx.tree = {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(20):
            rel = "pkg/file%02d.txt" % i
            data = lines_text(400, "file%02d" % i)
            z.writestr(rel, data)
            ctx.tree[rel] = data
    write(os.path.join(ctx.dir, "pkg.zip"), buf.getvalue())


class ZipHolds:
    def __call__(self, ctx, run):
        path = ctx.path("out")
        try:
            with zipfile.ZipFile(path) as z:
                found = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        except Exception as e:
            return False, "%s cannot be opened as a zip archive: %s" % (ctx.vars["out"], type(e).__name__)
        missing_ = [n for n, b in ctx.tree.items() if found.get(n) != b]
        if missing_:
            return False, "%d of %d files missing or different" % (len(missing_), len(ctx.tree))
        return True, "all %d files are in the archive" % len(ctx.tree)

    def damage(self, ctx):
        p = ctx.path("out")
        with open(p, "rb") as f:
            data = f.read()
        with open(p, "wb") as f:
            f.write(data[: len(data) // 2])


# ---------------------------------------------------------------- programming languages

C_SRC = r'''#include <stdio.h>
int main(void) {
    for (int i = 0; i < 5000; i++)
        printf("line %06d the quick brown fox jumps over the lazy dog\n", i);
    return 0;
}
'''
CPP_SRC = r'''#include <iostream>
#include <iomanip>
int main() {
    for (int i = 0; i < 5000; i++)
        std::cout << "line " << std::setw(6) << std::setfill('0') << i
                  << " the quick brown fox jumps over the lazy dog\n";
    return 0;
}
'''
GO_SRC = r'''package main

import "fmt"

func main() {
	for i := 0; i < 5000; i++ {
		fmt.Printf("line %06d the quick brown fox jumps over the lazy dog\n", i)
	}
}
'''
RUST_SRC = r'''fn main() {
    for i in 0..5000 {
        println!("line {:06} the quick brown fox jumps over the lazy dog", i);
    }
}
'''
C_SAFE = r'''#include <stdio.h>
int main(void) {
    for (int i = 0; i < 5000; i++)
        printf("line %06d the quick brown fox jumps over the lazy dog\n", i);
    /* stdout is buffered: errors may only show when it is flushed and closed */
    if (fclose(stdout) != 0) { perror("stdout"); return 1; }
    return 0;
}
'''
CPP_SAFE = r'''#include <iostream>
#include <iomanip>
int main() {
    for (int i = 0; i < 5000; i++)
        std::cout << "line " << std::setw(6) << std::setfill('0') << i
                  << " the quick brown fox jumps over the lazy dog\n";
    std::cout.flush();
    if (!std::cout) { std::cerr << "write error\n"; return 1; }
    return 0;
}
'''
GO_SAFE = r'''package main

import (
	"fmt"
	"os"
)

func main() {
	for i := 0; i < 5000; i++ {
		if _, err := fmt.Printf("line %06d the quick brown fox jumps over the lazy dog\n", i); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
}
'''
JAVA_SAFE = r'''public class AppSafe {
    public static void main(String[] args) {
        for (int i = 0; i < 5000; i++)
            System.out.printf("line %06d the quick brown fox jumps over the lazy dog%n", i);
        System.out.flush();
        if (System.out.checkError()) { System.err.println("write error"); System.exit(1); }
    }
}
'''
JAVA_SRC = r'''public class App {
    public static void main(String[] args) {
        for (int i = 0; i < 5000; i++)
            System.out.printf("line %06d the quick brown fox jumps over the lazy dog%n", i);
    }
}
'''


def compile_once(name, source, build, safe=None):
    """Compile `source` (and the safer version, if given) once into ~/cache/<name>/.

    `build` is (source file name, command); `safe` is (source text, source file name, command).
    Returns a description for the record.
    """
    def one(d, text, fname, cmd, env):
        with open(os.path.join(d, fname), "w") as f:
            f.write(text)
        r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, env=env, timeout=600)
        if r.returncode != 0:
            raise RuntimeError("build failed: %s" % r.stderr[-2000:])

    def prepare(cache):
        d = os.path.join(cache, name)
        os.makedirs(d, exist_ok=True)
        env = dict(os.environ, HOME=os.path.expanduser("~"), GOCACHE=os.path.join(cache, "gocache"),
                   GOPATH=os.path.join(cache, "gopath"))
        one(d, source, build[0], build[1], env)
        rec = {"source": source, "build": " ".join(build[1]), "dir": d}
        if safe:
            one(d, safe[0], safe[1], safe[2], env)
            rec["safe_source"] = safe[0]
            rec["safe_build"] = " ".join(safe[2])
        return rec
    return prepare


def copy_from_cache(name, files):
    def setup(ctx):
        ctx.expected = TEXT
        for f in files:
            shutil.copy2(os.path.join(ctx.cache, name, f), os.path.join(ctx.dir, f))
    return setup


LANGS = [
    # id, tool, command, prepare, setup, promise, url, version, label
    ("c-printf", "c", "./app > {out}",
     compile_once("c", C_SRC, ("app.c", ["gcc", "-O2", "-o", "app", "app.c"]), (C_SAFE, "app_safe.c", ["gcc", "-O2", "-o", "app_safe", "app_safe.c"])), copy_from_cache("c", ["app", "app_safe"]),
     "printf writes each line to standard output.", "https://en.cppreference.com/w/c/io/fprintf",
     "gcc --version | head -1", "./app > out.txt   (a C program that prints with printf and returns 0)"),
    ("cpp-cout", "c++", "./app > {out}",
     compile_once("cpp", CPP_SRC, ("app.cpp", ["g++", "-O2", "-o", "app", "app.cpp"]), (CPP_SAFE, "app_safe.cpp", ["g++", "-O2", "-o", "app_safe", "app_safe.cpp"])), copy_from_cache("cpp", ["app", "app_safe"]),
     "std::cout writes each line to standard output.", "https://en.cppreference.com/w/cpp/io/cout",
     "g++ --version | head -1", "./app > out.txt   (a C++ program that prints with std::cout)"),
    ("go-printf", "go", "./app > {out}",
     compile_once("go", GO_SRC, ("main.go", ["go", "build", "-o", "app", "main.go"]), (GO_SAFE, "safe.go", ["go", "build", "-o", "app_safe", "safe.go"])), copy_from_cache("go", ["app", "app_safe"]),
     "fmt.Printf writes each line to standard output.", "https://pkg.go.dev/fmt#Printf",
     "go version", "./app > out.txt   (a Go program that prints with fmt.Printf)"),
    ("rust-println", "rust", "./app > {out}",
     compile_once("rust", RUST_SRC, ("main.rs", ["rustc", "-O", "-o", "app", "main.rs"])), copy_from_cache("rust", ["app"]),
     "println! writes each line to standard output.", "https://doc.rust-lang.org/std/macro.println.html",
     "rustc --version", "./app > out.txt   (a Rust program that prints with println!)"),
    ("java-printf", "java", "java -cp . App > {out}",
     compile_once("java", JAVA_SRC, ("App.java", ["javac", "App.java"]), (JAVA_SAFE, "AppSafe.java", ["javac", "AppSafe.java"])), copy_from_cache("java", ["App.class", "AppSafe.class"]),
     "System.out.printf writes each line to standard output.",
     "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/io/PrintStream.html",
     "java -version 2>&1 | head -1", "java App > out.txt   (a Java program that prints with System.out)"),
    ("ruby-puts", "ruby", "ruby -e '5000.times { |i| puts format(\"line %06d the quick brown fox jumps over the lazy dog\", i) }' > {out}",
     None, expect(TEXT), "puts writes each line to standard output.", "https://docs.ruby-lang.org/en/master/Kernel.html#method-i-puts",
     "ruby --version", "ruby app.rb > out.txt   (app.rb prints with puts)"),
    ("php-echo", "php", "php -r 'for ($i = 0; $i < 5000; $i++) printf(\"line %06d the quick brown fox jumps over the lazy dog\\n\", $i);' > {out}",
     None, expect(TEXT), "printf writes each line to standard output.", "https://www.php.net/manual/en/function.printf.php",
     "php --version | head -1", "php app.php > out.txt   (app.php prints with printf)"),
    ("perl-printf", "perl", "perl -e 'printf(\"line %06d the quick brown fox jumps over the lazy dog\\n\", $_) for 0..4999' > {out}",
     None, expect(TEXT), "printf writes each line to standard output.", "https://perldoc.perl.org/functions/printf",
     "perl -e 'print $^V'", "perl app.pl > out.txt   (app.pl prints with printf)"),
    ("python3-write-no-close", "python3",
     "python3 -c \"f = open('{out}', 'w')\nfor i in range(5000): f.write('line %06d the quick brown fox jumps over the lazy dog\\n' % i)\"",
     None, expect(TEXT), "f.write writes each line to the file.", "https://docs.python.org/3/library/io.html#io.TextIOBase.write",
     "python3 --version", "python3 app.py   (app.py opens out.txt and writes, but never closes it)"),
    ("python3-write-with", "python3",
     "python3 -c \"\nwith open('{out}', 'w') as f:\n    for i in range(5000): f.write('line %06d the quick brown fox jumps over the lazy dog\\n' % i)\"",
     None, expect(TEXT), "f.write writes each line to the file.", "https://docs.python.org/3/library/io.html#io.TextIOBase.write",
     "python3 --version", "python3 app.py   (app.py writes out.txt inside a with block)"),
    ("node-writefilesync", "node",
     "node -e \"let s = ''; for (let i = 0; i < 5000; i++) s += 'line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog\\n'; require('fs').writeFileSync('{out}', s)\"",
     None, expect(TEXT), "fs.writeFileSync writes the data to the file.", "https://nodejs.org/api/fs.html#fswritefilesyncfile-data-options",
     "node --version", "node app.js   (app.js saves out.txt with fs.writeFileSync)"),
    ("node-createwritestream", "node",
     "node -e \"const w = require('fs').createWriteStream('{out}'); for (let i = 0; i < 5000; i++) w.write('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog\\n'); w.end()\"",
     None, expect(TEXT), "A write stream writes the data to the file.", "https://nodejs.org/api/fs.html#fscreatewritestreampath-options",
     "node --version", "node app.js   (app.js saves out.txt with fs.createWriteStream)"),
]

SAFE_CURES = {
    "c-printf": ("./app_safe > {out}", "in the program: check fclose(stdout) before returning"),
    "cpp-cout": ("./app_safe > {out}", "in the program: flush std::cout and check it before returning"),
    "go-printf": ("./app_safe > {out}", "in the program: check the error that fmt.Printf returns"),
    "java-printf": ("java -cp . AppSafe > {out}", "in the program: call System.out.checkError() at the end"),
}


def language_cases():
    out = []
    for cid, tool, cmd, prepare, setup, promise, url, ver, label in LANGS:
        faults = [(F.DevFull(), "dev-full"), (F.DiskFull(8192), "disk-full-middle")]
        if "write" in cid:
            faults = [(F.DiskFull(8192), "disk-full-middle")]
        for fault, fid in faults:
            cures = []
            if cid in SAFE_CURES:
                cures = [Cure(SAFE_CURES[cid][0], SAFE_CURES[cid][1])]
            out.append(Case("%s--%s" % (cid, fid), tool, "languages", cmd, promise, url, fault,
                            C.OutputEquals(), setup, ver, out="out.txt", label=label, prepare=prepare,
                            programs=[{"c": "gcc", "c++": "g++", "rust": "rustc"}.get(tool, tool)],
                            cures=cures))
    return out


# ---------------------------------------------------------------- shell forms

BASH = "https://www.gnu.org/software/bash/manual/html_node/"


def setup_list_of_logs(ctx):
    setup_logs(ctx)
    write(os.path.join(ctx.dir, "list.txt"), b"".join(b"%s\n" % r.encode() for r in sorted(ctx.originals)))


MAKEFILE_PIPE = b"all:\n\tcat data.txt | gzip > data.txt.gz\n"
MAKEFILE_PLAIN = b"all:\n\tgzip -c data.txt > data.txt.gz\n"


def with_file(name, data, then):
    def setup(ctx):
        then(ctx)
        write(os.path.join(ctx.dir, name), data)
    return setup


def shell_cases():
    missing_input = lambda prog: F.StepFails(prog, "its input file is missing", remove_input("data.txt"), missing("data.txt"))
    out = [
        Case("semicolon-then-echo--step-fails", "bash ;", "shell", "cp data.txt copy.txt; echo copied",
             "The file is copied, then a message is printed.", BASH + "Lists.html",
             missing_input("cp"), C.OutputEquals(var="out"), setup_text, "bash --version | head -1",
             out="copy.txt", programs=["bash", "cp"],
             cures=[Cure("cp data.txt copy.txt && echo copied", "use && instead of ;")]),
        Case("and-then-echo--step-fails", "bash &&", "shell", "cp data.txt copy.txt && echo copied",
             "The file is copied, then a message is printed.", BASH + "Lists.html",
             missing_input("cp"), C.OutputEquals(var="out"), setup_text, "bash --version | head -1",
             out="copy.txt", programs=["bash", "cp"]),
        Case("command-substitution--step-fails", "bash $( )", "shell", "x=$(cat data.txt); printf '%s\\n' \"$x\" > copy.txt",
             "The file's text is read into a variable and written to copy.txt.", BASH + "Command-Substitution.html",
             missing_input("cat"), C.OutputEquals(var="out"), setup_text, "bash --version | head -1",
             out="copy.txt", programs=["bash", "cat"],
             cures=[Cure("x=$(cat data.txt) && printf '%s\\n' \"$x\" > copy.txt", "add && after the assignment")]),
        Case("pipe-tee--step-fails", "bash pipe", "shell", "cat data.txt | tee copy.txt > /dev/null",
             "The pipeline copies data.txt into copy.txt.", BASH + "Pipelines.html",
             missing_input("cat"), C.OutputEquals(var="out"), setup_text, "bash --version | head -1",
             out="copy.txt", programs=["bash", "cat", "tee"],
             cures=[Cure("set -o pipefail; cat data.txt | tee copy.txt > /dev/null", "set -o pipefail")]),
        Case("set-e-pipe--step-fails", "bash set -e", "shell", "set -e; cat data.txt | gzip > data.txt.gz",
             "With set -e, the script stops if a command fails; the pipeline compresses data.txt.", BASH + "The-Set-Builtin.html",
             missing_input("cat"), C.OutputEquals(decode=C.gunzip), setup_text, "bash --version | head -1",
             out="data.txt.gz", programs=["bash", "cat", "gzip"],
             cures=[Cure("set -eo pipefail; cat data.txt | gzip > data.txt.gz", "set -eo pipefail")]),
        Case("sh-pipe--step-fails", "sh pipe", "shell", "cat data.txt | gzip > data.txt.gz",
             "The pipeline compresses data.txt into data.txt.gz.", "https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html#tag_19_09_02",
             missing_input("cat"), C.OutputEquals(decode=C.gunzip), setup_text, "dpkg-query -W -f='dash ${Version}' dash 2>/dev/null || readlink -f /bin/sh",
             out="data.txt.gz", programs=["sh", "cat", "gzip"], shell="sh",
             cures=[Cure("gzip -c data.txt > data.txt.gz", "no pipe: gzip -c reads the file itself")]),
        Case("while-read-gzip--step-fails", "bash while loop", "shell", "while read -r f; do gzip \"$f\"; done < list.txt",
             "Every file named in list.txt is compressed with gzip.", BASH + "Looping-Constructs.html",
             F.StepFails("gzip", "logs/app2.log.gz already exists from an earlier day", logs_with_old_archive),
             C.AllGzipped(), setup_list_of_logs, "bash --version | head -1; gzip --version | head -1",
             programs=["bash", "gzip"],
             cures=[Cure("while read -r f; do gzip \"$f\" || exit 1; done < list.txt", "add || exit 1 inside the loop")]),
        Case("make-pipe--step-fails", "make", "shell", "make",
             "make runs the recipe, which compresses data.txt into data.txt.gz, and stops at the first error.",
             "https://www.gnu.org/software/make/manual/html_node/Errors.html",
             missing_input("cat"), C.OutputEquals(decode=C.gunzip), with_file("Makefile", MAKEFILE_PIPE, setup_text),
             "make --version | head -1", out="data.txt.gz", programs=["make", "sh", "cat", "gzip"],
             label="make   (the recipe is: cat data.txt | gzip > data.txt.gz)",
             cures=[Cure("make SHELL=/bin/bash .SHELLFLAGS='-o pipefail -c'", "run the recipe with pipefail")]),
        Case("make-plain--step-fails", "make", "shell", "make",
             "make runs the recipe, which compresses data.txt into data.txt.gz, and stops at the first error.",
             "https://www.gnu.org/software/make/manual/html_node/Errors.html",
             missing_input("gzip"), C.OutputEquals(decode=C.gunzip), with_file("Makefile", MAKEFILE_PLAIN, setup_text),
             "make --version | head -1", out="data.txt.gz", programs=["make", "gzip"],
             label="make   (the recipe is: gzip -c data.txt > data.txt.gz)"),
        Case("parallel-gzip--step-fails", "parallel", "shell", "parallel gzip ::: logs/*.log",
             "GNU parallel compresses every .log file in logs.", "https://www.gnu.org/software/parallel/man.html",
             F.StepFails("gzip", "logs/app2.log.gz already exists from an earlier day", logs_with_old_archive),
             C.AllGzipped(), setup_logs, "parallel --version | head -1", programs=["parallel", "gzip"]),
    ]
    return out


# ---------------------------------------------------------------- downloads

def serve_script(ctx):
    body = b"#!/bin/sh\necho installing > installed.txt\n"
    ctx.expected = b"installing\n"
    plan = Plan(body=body, content_type="text/x-shellscript")
    ctx.plans.append(plan)
    ctx.vars["url"] = ctx.server.add(ctx.token, "install.sh", plan)


def serve_nolength(ctx):
    serve_file(ctx)
    ctx.plans[-1].send_length = False


CURL = "https://curl.se/docs/manpage.html"


def download_cases():
    out = [
        Case("curl-fsSL-pipe-bash--http-404", "curl", "downloads", "curl -fsSL {url} | bash",
             "The install script at the address is downloaded and run.", CURL + "#-f",
             F.HttpStatus(404), C.OutputEquals(var="out"), serve_script, "curl --version | head -1; bash --version | head -1",
             out="installed.txt", programs=["curl", "bash"],
             cures=[Cure("set -o pipefail; curl -fsSL {url} | bash", "set -o pipefail"),
                    Cure("curl -fsSL -o install.sh {url} && bash install.sh", "download first, then run")]),
        Case("curl-sSL-pipe-sh--http-404", "curl", "downloads", "curl -sSL {url} | sh",
             "The install script at the address is downloaded and run.", CURL + "#-L",
             F.HttpStatus(404), C.OutputEquals(var="out"), serve_script, "curl --version | head -1",
             out="installed.txt", programs=["curl", "sh"]),
        Case("curl-remote-name--http-404", "curl", "downloads", "curl -sO {url}",
             "curl -O saves the content at the address into a file named like the address.", CURL + "#-O",
             F.HttpStatus(404), C.OutputEquals(var="out"), serve_file, "curl --version | head -1",
             out="file.txt", cures=[Cure("curl -sfO {url}", "add --fail (-f)")]),
        Case("curl-o--http-cut-no-length", "curl", "downloads", "curl -s -o {out} {url}",
             "curl -o saves the content at the address into the named file.", CURL + "#-o",
             HttpCutNoLength(), C.OutputEquals(), serve_nolength, "curl --version | head -1", out="file.txt"),
        Case("wget-O--http-cut-no-length", "wget", "downloads", "wget -q -O {out} {url}",
             "wget -O writes the downloaded document to the named file.", "https://www.gnu.org/software/wget/manual/wget.html",
             HttpCutNoLength(), C.OutputEquals(), serve_nolength, "wget --version | head -1", out="file.txt", time_limit=120),
        Case("wget-qO-pipe-tar--http-404", "wget", "downloads", "wget -qO- {url} | tar -xzf -",
             "The archive at the address is downloaded and unpacked into this folder.", "https://www.gnu.org/software/wget/manual/wget.html",
             F.HttpStatus(404), C.TreeEquals(), serve_targz, "wget --version | head -1; tar --version | head -1",
             programs=["wget", "tar"]),
        Case("aria2c--http-404", "aria2c", "downloads", "aria2c -q -o {out} {url}",
             "aria2c downloads the file at the address.", "https://aria2.github.io/manual/en/html/aria2c.html",
             F.HttpStatus(404), C.OutputEquals(), serve_file, "aria2c --version | head -1", out="file.txt"),
        Case("aria2c--http-cut", "aria2c", "downloads", "aria2c -q -o {out} {url}",
             "aria2c downloads the file at the address.", "https://aria2.github.io/manual/en/html/aria2c.html",
             F.HttpCut(), C.OutputEquals(), serve_file, "aria2c --version | head -1", out="file.txt", time_limit=120),
    ]
    return out


class HttpCutNoLength(F.HttpCut):
    needs_trace = False
    id = "http-cut-no-length"
    description = ("Our local server sends half of the file without stating its length, "
                   "then closes the connection.")


ALL = writer_cases() + damaged_cases() + copy_cases() + language_cases() + shell_cases() + download_cases()
