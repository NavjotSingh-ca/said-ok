"""Stage 6 cases, part 2: more languages, more shells and shell forms,
checksum and signature checks, and git on a full disk.
"""

import hashlib
import json
import os
import shutil
import subprocess
import zlib

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, expect, lines_text, missing, remove_input, setup_gzip_text, write
from cases_more import DiskFullDir, compile_once, copy_from_cache

SMALL = 8192
LINE_FMT = "line %06d the quick brown fox jumps over the lazy dog"


def files_setup(files, expected=TEXT, cache=None):
    def setup(ctx):
        for name, data in files.items():
            write(os.path.join(ctx.dir, name), data.encode() if isinstance(data, str) else data)
        if cache:
            for name, fs in cache.items():
                for f in fs:
                    shutil.copy2(os.path.join(ctx.cache, name, f), os.path.join(ctx.dir, f))
        ctx.expected = expected
    return setup


# ---------------------------------------------------------------- languages

LUA = 'for i = 0, 4999 do print(string.format("%s", i)) end\n' % LINE_FMT
TCL = 'for {set i 0} {$i < 5000} {incr i} { puts [format "%s" $i] }\n' % LINE_FMT
R_SRC = 'for (i in 0:4999) cat(sprintf("%s\\n", i))\n' % LINE_FMT
OCAML = 'let () = for i = 0 to 4999 do Printf.printf "%s\\n" i done\n' % LINE_FMT
ERL = ('#!/usr/bin/env escript\n'
       'main(_) -> [io:format("line ~6..0B the quick brown fox jumps over the lazy dog~n", [I])'
       ' || I <- lists:seq(0, 4999)].\n')
EXS = ('for i <- 0..4999, do: IO.puts("line #{String.pad_leading(Integer.to_string(i), 6, "0")}'
       ' the quick brown fox jumps over the lazy dog")\n')
CS = r'''using System;
class App {
    static void Main() {
        for (int i = 0; i < 5000; i++)
            Console.WriteLine("line " + i.ToString("D6") + " the quick brown fox jumps over the lazy dog");
    }
}
'''
GO_WRITEFILE = r'''package main

import (
	"fmt"
	"log"
	"os"
	"strings"
)

func main() {
	var b strings.Builder
	for i := 0; i < 5000; i++ {
		fmt.Fprintf(&b, "line %06d the quick brown fox jumps over the lazy dog\n", i)
	}
	if err := os.WriteFile(os.Args[1], []byte(b.String()), 0o644); err != nil {
		log.Fatal(err)
	}
}
'''
RUST_FSWRITE = r'''use std::fmt::Write;
fn main() {
    let mut s = String::new();
    for i in 0..5000 {
        writeln!(s, "line {:06} the quick brown fox jumps over the lazy dog", i).unwrap();
    }
    let path = std::env::args().nth(1).unwrap();
    std::fs::write(path, s).unwrap();
}
'''
JSON_VALUE = {"items": [{"id": i, "name": "item %d" % i} for i in range(3000)]}
JSON_BYTES = json.dumps(JSON_VALUE).encode()
NODE_LINE = "'line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog\\n'"

LANGS2 = [
    # id, tool, program, command, setup, prepare, promise, url, version, label, faults
    ("lua-print", "lua", "lua5.4", "lua5.4 app.lua > {out}", files_setup({"app.lua": LUA}), None,
     "print writes each line to standard output.", "https://www.lua.org/manual/5.4/manual.html#pdf-print",
     "lua5.4 -v", "lua app.lua > out.txt   (app.lua prints with print)", "dev middle"),
    ("tcl-puts", "tclsh", "tclsh", "tclsh app.tcl > {out}", files_setup({"app.tcl": TCL}), None,
     "puts writes each line to standard output.", "https://www.tcl-lang.org/man/tcl8.6/TclCmd/puts.htm",
     "echo 'puts [info patchlevel]' | tclsh", "tclsh app.tcl > out.txt   (app.tcl prints with puts)", "dev middle"),
    ("rscript-cat", "Rscript", "Rscript", "Rscript app.R > {out}", files_setup({"app.R": R_SRC}), None,
     "cat writes each line to standard output.", "https://stat.ethz.ch/R-manual/R-devel/library/base/html/cat.html",
     "Rscript --version 2>&1", "Rscript app.R > out.txt   (app.R prints with cat)", "dev middle"),
    ("ocaml-printf", "ocaml", "ocaml", "ocaml app.ml > {out}", files_setup({"app.ml": OCAML}), None,
     "Printf.printf writes each line to standard output.", "https://ocaml.org/manual/5.2/api/Printf.html",
     "ocaml -version", "ocaml app.ml > out.txt   (app.ml prints with Printf.printf)", "dev middle"),
    ("escript-io-format", "erlang", "escript", "escript app.erl > {out}", files_setup({"app.erl": ERL}), None,
     "io:format writes each line to standard output.", "https://www.erlang.org/doc/apps/stdlib/io.html#format/2",
     "erl -noshell -eval 'io:format(\"~s~n\", [erlang:system_info(otp_release)]), halt().'",
     "escript app.erl > out.txt   (app.erl prints with io:format)", "dev middle"),
    ("elixir-io-puts", "elixir", "elixir", "elixir app.exs > {out}", files_setup({"app.exs": EXS}), None,
     "IO.puts writes each line to standard output.", "https://hexdocs.pm/elixir/IO.html#puts/2",
     "elixir --version 2>&1 | tail -1", "elixir app.exs > out.txt   (app.exs prints with IO.puts)", "dev middle"),
    ("csharp-console", "c#", "mono", "mono app.exe > {out}", files_setup({}, cache={"cs": ["app.exe"]}),
     compile_once("cs", CS, ("app.cs", ["mcs", "-out:app.exe", "app.cs"])),
     "Console.WriteLine writes each line to standard output.", "https://learn.microsoft.com/en-us/dotnet/api/system.console.writeline",
     "mono --version | head -1", "mono app.exe > out.txt   (a C# program that prints with Console.WriteLine)", "dev middle"),
    ("php-file-put-contents", "php", "php",
     "php -r '$s = \"\"; for ($i = 0; $i < 5000; $i++) $s .= sprintf(\"line %06d the quick brown fox jumps over the lazy dog\\n\", $i); file_put_contents(\"{out}\", $s);'",
     files_setup({}), None, "file_put_contents writes the data to the file.", "https://www.php.net/manual/en/function.file-put-contents.php",
     "php --version | head -1", "php app.php   (app.php saves out.txt with file_put_contents)", "middle"),
    ("python3-json-dump", "python3", "python3",
     "python3 -c \"import json; json.dump({v}, open('{out}', 'w'))\"".replace(
         "{v}", "{'items': [{'id': i, 'name': 'item %d' % i} for i in range(3000)]}"),
     files_setup({}, JSON_BYTES), None, "json.dump writes the value to the file.", "https://docs.python.org/3/library/json.html#json.dump",
     "python3 --version", "python3 app.py   (app.py saves out.json with json.dump(value, open(path, 'w')))", "middle"),
    ("node-stdout-write", "node", "node",
     "node -e \"for (let i = 0; i < 5000; i++) process.stdout.write(%s)\" > {out}" % NODE_LINE,
     files_setup({}), None, "process.stdout.write writes the data to standard output.", "https://nodejs.org/api/process.html#processstdout",
     "node --version", "node app.js > out.txt   (app.js prints with process.stdout.write)", "dev middle"),
    ("go-os-writefile", "go", "go", "./app {out}", files_setup({}, cache={"gowf": ["app"]}),
     compile_once("gowf", GO_WRITEFILE, ("main.go", ["go", "build", "-o", "app", "main.go"])),
     "os.WriteFile writes the data to the file.", "https://pkg.go.dev/os#WriteFile",
     "go version", "./app out.txt   (a Go program that saves the file with os.WriteFile and checks the error)", "middle"),
    ("rust-fs-write", "rust", "rustc", "./app {out}", files_setup({}, cache={"rustwf": ["app"]}),
     compile_once("rustwf", RUST_FSWRITE, ("main.rs", ["rustc", "-O", "-o", "app", "main.rs"])),
     "std::fs::write writes the data to the file.", "https://doc.rust-lang.org/std/fs/fn.write.html",
     "rustc --version", "./app out.txt   (a Rust program that saves the file with std::fs::write and unwrap)", "middle"),
]


def language_cases():
    out = []
    for cid, tool, prog, cmd, setup, prepare, promise, url, ver, label, faults in LANGS2:
        for f in faults.split():
            fault = F.DevFull() if f == "dev" else F.DiskFull(SMALL)
            name = "out.json" if "json" in cid else "out.txt"
            cures = []
            if cid in ("lua-print", "rscript-cat"):
                cures = [Cure("set -o pipefail; " + cmd.replace(" > {out}", " | cat > {out}"),
                              "set -o pipefail, and pipe through cat, which reports write errors")]
            elif cid == "php-file-put-contents":
                cures = [Cure(cmd.replace('file_put_contents(\"{out}\", $s);', 'if (file_put_contents(\"{out}\", $s) === false) exit(1);'),
                              "in the program: exit(1) when file_put_contents returns false")]
            c = Case("%s--%s" % (cid, fault.id), tool, "languages", cmd, promise, url, fault,
                     C.OutputEquals(), setup, ver, out=name, label=label, prepare=prepare, programs=[prog], cures=cures)
            if cid == "go-os-writefile":
                c.env = {"GOCACHE": "/tmp/gocache"}
            out.append(c)
    return out


# ---------------------------------------------------------------- other shells, and more bash forms

PIPE_GZIP = "cat data.txt | gzip > data.txt.gz"
SHELLS = [
    # shell, version command, cure
    ("zsh", "zsh --version", ("setopt pipefail; " + PIPE_GZIP, "setopt pipefail")),
    ("ksh", "ksh -c 'echo ${.sh.version}'", ("set -o pipefail; " + PIPE_GZIP, "set -o pipefail")),
    ("busybox sh", "busybox 2>&1 | head -1", ("set -o pipefail; " + PIPE_GZIP, "set -o pipefail")),
    ("fish", "fish --version", (PIPE_GZIP + "; and test $pipestatus[1] -eq 0", "check $pipestatus[1]")),
]
BASH = "https://www.gnu.org/software/bash/manual/html_node/"


def shell_cases():
    out = []
    for shell, ver, (cure_cmd, cure_label) in SHELLS:
        sid = shell.replace(" ", "-")
        out.append(Case("%s-pipe-cat-gzip--step-fails" % sid, "%s pipe" % shell, "shell", PIPE_GZIP,
                        "The pipeline compresses data.txt into data.txt.gz.",
                        {"zsh": "https://zsh.sourceforge.io/Doc/Release/Shell-Grammar.html#Pipelines",
                         "ksh": "https://man7.org/linux/man-pages/man1/ksh93.1.html",
                         "busybox sh": "https://busybox.net/downloads/BusyBox.html",
                         "fish": "https://fishshell.com/docs/current/language.html#piping"}[shell],
                        F.StepFails("cat", "its input file is missing", remove_input("data.txt"), missing("data.txt")),
                        C.OutputEquals(decode=C.gunzip), setup_gzip_text, ver, out="data.txt.gz", shell=shell,
                        cures=[Cure(cure_cmd, cure_label)], programs=[shell.split()[0], "cat", "gzip"],
                        label="%s -c '%s'" % (shell, PIPE_GZIP)))
    step = lambda: F.StepFails("gzip", "its input file is missing", remove_input("data.txt"), missing("data.txt"))
    forms = [
        ("background-wait", "bash & wait", "gzip -c data.txt > data.txt.gz & wait",
         "The script waits for the background job and reports how it went.", BASH + "Job-Control-Builtins.html",
         [Cure("gzip -c data.txt > data.txt.gz & wait $!", "wait for the job's process id: wait $!")]),
        ("set-e-if", "bash set -e", "set -e; if gzip -c data.txt > data.txt.gz; then echo compressed; fi; echo finished",
         "With set -e, the script stops at the first failing command.", BASH + "The-Set-Builtin.html",
         [Cure("set -e; if gzip -c data.txt > data.txt.gz; then echo compressed; else exit 1; fi; echo finished", "add an else branch that exits")]),
        ("timeout", "timeout", "timeout 30 gzip -c data.txt > data.txt.gz",
         "timeout runs the command and ends with its exit code.", "https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html", []),
        ("trap-exit", "bash trap", "trap 'echo cleaning up' EXIT; gzip -c data.txt > data.txt.gz",
         "The script ends with the exit code of its last command.", BASH + "Bourne-Shell-Builtins.html#index-trap", []),
        ("source-script", "bash source", "printf 'gzip -c data.txt > data.txt.gz\\necho done\\n' > job.sh; . ./job.sh",
         "The sourced script runs its commands.", BASH + "Bash-Builtins.html#index-source",
         [Cure("printf 'set -e\\ngzip -c data.txt > data.txt.gz\\necho done\\n' > job.sh; . ./job.sh", "set -e at the top of the sourced file")]),
    ]
    for cid, tool, cmd, promise, url, cures in forms:
        out.append(Case("%s--step-fails" % cid, tool, "shell", cmd, promise, url, step(),
                        C.OutputEquals(decode=C.gunzip), setup_gzip_text, "bash --version | head -1",
                        out="data.txt.gz", cures=cures, programs=["bash", "gzip"] if tool != "timeout" else ["timeout", "gzip"]))
    # local hides the exit code of the command substitution, so "|| return 1" never fires.
    out.append(Case("local-assignment--step-fails", "bash local", "shell",
                    "f() { local n=$(wc -l < data.txt) || return 1; echo \"$n\" > {out}; }; f",
                    "The function returns 1 when counting the lines fails.", BASH + "Bash-Builtins.html#index-local",
                    F.StepFails("bash", "data.txt is missing", remove_input("data.txt"), missing("data.txt")),
                    C.OutputEquals(), files_setup({"data.txt": TEXT}, b"5000\n"), "bash --version | head -1",
                    out="count.txt", programs=["bash", "wc"],
                    cures=[Cure("f() { local n; n=$(wc -l < data.txt) || return 1; echo \"$n\" > {out}; }; f",
                                "declare first, then assign on its own line: local n; n=$(...) || return 1")]))
    # A cron-style line: output and errors appended to a log on a full disk.
    out.append(Case("cron-append-log--disk-full-middle", "bash redirect", "shell",
                    "gzip -c data.txt >> {out} 2>&1",
                    "The command's output and messages are appended to the log file.", BASH + "Redirections.html",
                    F.DiskFull(SMALL), C.OutputEquals(decode=C.gunzip), setup_gzip_text, "bash --version | head -1",
                    out="data.txt.gz", programs=["bash", "gzip"]))
    out.append(Case("redirect--read-only-dir", "bash redirect", "shell", "gzip -c data.txt > {outdir}/data.txt.gz",
                    "The redirect writes the output to the file.", BASH + "Redirections.html",
                    RoDest(), DestGz(), setup_gzip_dest, "bash --version | head -1", programs=["bash", "gzip"]))
    return out


def setup_gzip_dest(ctx):
    setup_gzip_text(ctx)
    d = os.path.join(ctx.dir, "ro")
    os.mkdir(d)
    ctx.vars["outdir"] = d


class RoDest(F.ReadOnlyDir):
    def apply(self, ctx):
        os.chmod(ctx.vars["outdir"], 0o555)
        ctx.notes["folder_mode"] = oct(os.stat(ctx.vars["outdir"]).st_mode & 0o777)


class DestGz(C.OutputEquals):
    def __call__(self, ctx, run):
        ctx.vars["dest"] = os.path.join(ctx.vars["outdir"], "data.txt.gz")
        self.var = "dest"
        self.decode = C.gunzip
        return super().__call__(ctx, run)

    def damage(self, ctx):
        self.var = "dest"
        super().damage(ctx)


# ---------------------------------------------------------------- checksum and signature checks

class FileIntact:
    """The job of a check is to pass only an unchanged file. Done = the file is unchanged."""

    def __init__(self, name):
        self.name = name

    def __call__(self, ctx, run):
        p = os.path.join(ctx.dir, self.name)
        if not os.path.exists(p):
            return False, "%s is missing, so there was nothing to vouch for" % self.name
        with open(p, "rb") as f:
            same = hashlib.sha256(f.read()).hexdigest() == ctx.original_sha
        return same, "%s is %s" % (self.name, "unchanged" if same else "changed since it was signed or summed")

    def damage(self, ctx):
        p = os.path.join(ctx.dir, self.name)
        with open(p, "r+b") as f:
            f.seek(100)
            b = f.read(1)
            f.seek(100)
            f.write(bytes([b[0] ^ 1]))


def setup_signed(kind):
    def setup(ctx):
        write(os.path.join(ctx.dir, "release.tar"), TEXT)
        ctx.original_sha = hashlib.sha256(TEXT).hexdigest()
        if kind == "sha256":
            write(os.path.join(ctx.dir, "SHA256SUMS"), (hashlib.sha256(TEXT).hexdigest() + "  release.tar\n").encode())
        elif kind == "md5":
            write(os.path.join(ctx.dir, "MD5SUMS"), (hashlib.md5(TEXT).hexdigest() + "  release.tar\n").encode())
        else:
            for f in os.listdir(os.path.join(ctx.cache, "keys-" + kind)):
                src = os.path.join(ctx.cache, "keys-" + kind, f)
                if os.path.isdir(src):
                    shutil.copytree(src, os.path.join(ctx.dir, f), ignore=shutil.ignore_patterns("S.*", "*.lock"))
                else:
                    shutil.copy2(src, os.path.join(ctx.dir, f))
            if kind == "gpg":
                os.chmod(os.path.join(ctx.dir, "gnupg"), 0o700)
                ctx.env = {"GNUPGHOME": os.path.join(ctx.dir, "gnupg")}
    return setup


def prepare_keys(kind):
    """Make a key and a signature of the release once, outside every run folder."""
    def prepare(cache):
        d = os.path.join(cache, "keys-" + kind)
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d)
        write(os.path.join(d, "release.tar"), TEXT)
        if kind == "gpg":
            g = os.path.join(d, "gnupg")
            os.mkdir(g, 0o700)
            # A plain keyring file, so no key daemon (keyboxd) keeps running after a run.
            write(os.path.join(g, "common.conf"), b"# no use-keyboxd\n")
            env = dict(os.environ, GNUPGHOME=g)
            subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "test@example.invalid", "ed25519", "sign", "never"],
                           env=env, check=True, capture_output=True)
            subprocess.run(["gpg", "--batch", "--detach-sign", "-o", os.path.join(d, "release.tar.sig"), os.path.join(d, "release.tar")],
                           env=env, check=True, capture_output=True)
            # gpg-agent must not keep running between runs
            subprocess.run(["gpgconf", "--kill", "all"], env=env, capture_output=True)
        elif kind == "openssl":
            subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519", "-out", os.path.join(d, "key.pem")], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", os.path.join(d, "key.pem"), "-pubout", "-out", os.path.join(d, "pub.pem")], check=True, capture_output=True)
            subprocess.run(["openssl", "genpkey", "-algorithm", "rsa", "-pkeyopt", "rsa_keygen_bits:2048", "-out", os.path.join(d, "rsa.pem")], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", os.path.join(d, "rsa.pem"), "-pubout", "-out", os.path.join(d, "rsa_pub.pem")], check=True, capture_output=True)
            subprocess.run(["openssl", "dgst", "-sha256", "-sign", os.path.join(d, "rsa.pem"), "-out", os.path.join(d, "release.tar.sig"),
                            os.path.join(d, "release.tar")], check=True, capture_output=True)
            os.unlink(os.path.join(d, "key.pem"))
            os.unlink(os.path.join(d, "pub.pem"))
            os.unlink(os.path.join(d, "rsa.pem"))
        elif kind == "ssh":
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "test@example.invalid", "-f", os.path.join(d, "id")],
                           check=True, capture_output=True)
            subprocess.run(["ssh-keygen", "-Y", "sign", "-f", os.path.join(d, "id"), "-n", "file", os.path.join(d, "release.tar")],
                           check=True, capture_output=True)
            with open(os.path.join(d, "id.pub")) as f:
                pub = f.read().strip()
            write(os.path.join(d, "allowed_signers"), ("test@example.invalid " + pub + "\n").encode())
            os.unlink(os.path.join(d, "id"))
        os.unlink(os.path.join(d, "release.tar"))
        return {"made": sorted(os.listdir(d))}
    return prepare


def verify_cases():
    out = []
    changed = lambda: F.InputDamaged("release.tar", "byte")
    specs = [
        ("sha256sum-c", "sha256sum", "sha256sum -c SHA256SUMS", "sha256", None,
         "sha256sum -c reads the sums and checks each file.", "https://www.gnu.org/software/coreutils/manual/html_node/md5sum-invocation.html",
         "sha256sum --version | head -1"),
        ("md5sum-c", "md5sum", "md5sum -c MD5SUMS", "md5", None,
         "md5sum -c reads the sums and checks each file.", "https://www.gnu.org/software/coreutils/manual/html_node/md5sum-invocation.html",
         "md5sum --version | head -1"),
        ("gpg-verify", "gpg", "gpg --verify release.tar.sig release.tar", "gpg", prepare_keys("gpg"),
         "gpg --verify checks the signature of the file.", "https://www.gnupg.org/documentation/manuals/gnupg/Operational-GPG-Commands.html",
         "gpg --version | head -1"),
        ("openssl-dgst-verify", "openssl", "openssl dgst -sha256 -verify rsa_pub.pem -signature release.tar.sig release.tar", "openssl",
         prepare_keys("openssl"), "openssl dgst -verify checks the signature of the file.", "https://docs.openssl.org/3.0/man1/openssl-dgst/",
         "openssl version"),
        ("ssh-keygen-verify", "ssh-keygen",
         "ssh-keygen -Y verify -f allowed_signers -I test@example.invalid -n file -s release.tar.sig < release.tar", "ssh",
         prepare_keys("ssh"), "ssh-keygen -Y verify checks the signature of the data.", "https://man.openbsd.org/ssh-keygen#Y~4",
         "ssh -V 2>&1"),
    ]
    for cid, tool, cmd, kind, prep, promise, url, ver in specs:
        out.append(Case("%s--input-byte-changed" % cid, tool, "security", cmd, promise, url, changed(),
                        FileIntact("release.tar"), setup_signed(kind), ver, prepare=prep))
    # The file to check is missing; with --ignore-missing it is skipped.
    for cid, cmd in (("sha256sum-c", "sha256sum -c SHA256SUMS"), ("sha256sum-c-ignore-missing", "sha256sum -c --ignore-missing SHA256SUMS")):
        out.append(Case("%s--file-missing" % cid, "sha256sum", "security", cmd,
                        "sha256sum -c checks each file named in the sums file.",
                        "https://www.gnu.org/software/coreutils/manual/html_node/md5sum-invocation.html",
                        F.StepFails("sha256sum", "the file named in SHA256SUMS is missing", remove_input("release.tar"), missing("release.tar")),
                        FileIntact("release.tar"), setup_signed("sha256"), "sha256sum --version | head -1"))
    return out


# ---------------------------------------------------------------- git on a full disk

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
           "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z", "GIT_CONFIG_NOSYSTEM": "1"}
FILES = {"src/f%02d.txt" % i: lines_text(400, "f%02d" % i) for i in range(10)}


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class GitRepoHas:
    """Reads the repository's files directly (no git program): the branch points at a
    commit whose tree holds every expected file with the expected content."""

    def __init__(self, var, bare=False, branch="main"):
        self.var, self.bare, self.branch = var, bare, branch

    def _gitdir(self, ctx):
        p = ctx.vars[self.var]
        p = p if os.path.isabs(p) else os.path.join(ctx.dir, p)
        return p if self.bare else os.path.join(p, ".git")

    def _ref(self, g):
        p = os.path.join(g, "refs", "heads", self.branch)
        if os.path.exists(p):
            return open(p).read().strip()
        pr = os.path.join(g, "packed-refs")
        if os.path.exists(pr):
            for line in open(pr):
                if line.strip().endswith("refs/heads/" + self.branch):
                    return line.split()[0]
        return None

    def _obj(self, g, sha):
        p = os.path.join(g, "objects", sha[:2], sha[2:])
        if os.path.exists(p):
            return zlib.decompress(open(p, "rb").read())
        return read_packed(g, sha)

    def __call__(self, ctx, run):
        g = self._gitdir(ctx)
        try:
            head = self._ref(g)
            if not head:
                return False, "branch %s is missing" % self.branch
            commit = self._obj(g, head)
            if commit is None:
                return False, "commit %s is missing" % head[:12]
            tree = commit.split(b"\0", 1)[1].split(b"\n")[0].split()[1].decode()
            want = {name: blob_sha(data) for name, data in FILES.items()}
            got = self._walk(g, tree, "")
            bad = [n for n in want if got.get(n) != want[n]]
            for n in want:
                if n not in bad:
                    o = self._obj(g, want[n])
                    if o is None or o.split(b"\0", 1)[1] != FILES[n]:
                        bad.append(n)
            if bad:
                return False, "%d of %d files wrong or missing, first: %s" % (len(bad), len(want), bad[0])
            return True, "branch %s has all %d files" % (self.branch, len(want))
        except Exception as e:
            return False, "repository cannot be read: %s: %s" % (type(e).__name__, str(e)[:200])

    def _walk(self, g, tree, prefix):
        out = {}
        data = self._obj(g, tree)
        if data is None:
            return out
        body = data.split(b"\0", 1)[1]
        i = 0
        while i < len(body):
            sp = body.index(b" ", i)
            nul = body.index(b"\0", sp)
            mode, name = body[i:sp], body[sp + 1:nul].decode()
            sha = body[nul + 1:nul + 21].hex()
            i = nul + 21
            if mode == b"40000":
                out.update(self._walk(g, sha, prefix + name + "/"))
            else:
                out[prefix + name] = sha
        return out

    def damage(self, ctx):
        g = self._gitdir(ctx)
        p = os.path.join(g, "refs", "heads", self.branch)
        if os.path.exists(p):
            os.unlink(p)
        pr = os.path.join(g, "packed-refs")
        if os.path.exists(pr):
            os.unlink(pr)


def read_packed(g, sha):
    """Find an object in the pack files (version 2 index), resolve deltas, return 'type size\\0body'."""
    pack_dir = os.path.join(g, "objects", "pack")
    if not os.path.isdir(pack_dir):
        return None
    for name in os.listdir(pack_dir):
        if not name.endswith(".idx"):
            continue
        idx = open(os.path.join(pack_dir, name), "rb").read()
        if idx[:4] != b"\xfftOc":
            continue
        n = int.from_bytes(idx[8 + 255 * 4:8 + 256 * 4], "big")
        shas = idx[8 + 1024:8 + 1024 + 20 * n]
        target = bytes.fromhex(sha)
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            s = shas[mid * 20:mid * 20 + 20]
            if s < target:
                lo = mid + 1
            else:
                hi = mid
        if lo < n and shas[lo * 20:lo * 20 + 20] == target:
            off_base = 8 + 1024 + 24 * n
            off = int.from_bytes(idx[off_base + 4 * lo:off_base + 4 * lo + 4], "big")
            if off & 0x80000000:
                big = 8 + 1024 + 28 * n + 8 * (off & 0x7fffffff)
                off = int.from_bytes(idx[big:big + 8], "big")
            pack = open(os.path.join(pack_dir, name[:-4] + ".pack"), "rb").read()
            t, body = _unpack_at(pack, off)
            kind = {1: b"commit", 2: b"tree", 3: b"blob", 4: b"tag"}[t]
            return kind + b" %d\0" % len(body) + body
    return None


def _unpack_at(pack, off):
    c = pack[off]
    t = (c >> 4) & 7
    i = off + 1
    while c & 0x80:
        c = pack[i]
        i += 1
    if t == 6:   # offset delta
        c = pack[i]
        i += 1
        base = c & 0x7f
        while c & 0x80:
            c = pack[i]
            i += 1
            base = ((base + 1) << 7) | (c & 0x7f)
        bt, bbody = _unpack_at(pack, off - base)
        d = zlib.decompressobj()
        delta = d.decompress(pack[i:])
        return bt, _apply_delta(bbody, delta)
    if t == 7:
        raise ValueError("ref delta not supported")
    d = zlib.decompressobj()
    return t, d.decompress(pack[i:])


def _apply_delta(base, delta):
    i = 0
    for _ in range(2):
        while delta[i] & 0x80:
            i += 1
        i += 1
    out = bytearray()
    while i < len(delta):
        op = delta[i]
        i += 1
        if op & 0x80:
            off = size = 0
            for k in range(4):
                if op & (1 << k):
                    off |= delta[i] << (8 * k)
                    i += 1
            for k in range(3):
                if op & (1 << (4 + k)):
                    size |= delta[i] << (8 * k)
                    i += 1
            out += base[off:off + (size or 0x10000)]
        else:
            out += delta[i:i + op]
            i += op
    return bytes(out)


def git(args, cwd, env):
    r = subprocess.run(["git"] + args, cwd=cwd, env=env, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.decode()[-500:]))


def git_env(ctx):
    env = dict(os.environ, HOME=ctx.dir, **GIT_ENV)
    return env


def setup_work_repo(ctx, commit=True):
    env = git_env(ctx)
    repo = os.path.join(ctx.dir, "work")
    for rel, data in FILES.items():
        write(os.path.join(repo, rel), data)
    git(["init", "-q", "-b", "main"], repo, env)
    if commit:
        git(["add", "."], repo, env)
        git(["commit", "-q", "-m", "files"], repo, env)
    ctx.env = dict(GIT_ENV, HOME=ctx.dir)
    ctx.vars["repo"] = repo
    return repo, env


class RepoOnFullDisk(DiskFullDir):
    """Move the repository (named by ctx.vars[var]) onto the small disk, then fill the disk."""

    def __init__(self, free, var):
        super().__init__(free)
        self.var = var

    def apply(self, ctx):
        src = ctx.vars[self.var]
        super().apply(ctx)
        dst = os.path.join(ctx.small_dir, os.path.basename(src))
        # Make room for the repository itself first, then fill the rest.
        os.unlink(ctx.filler)
        shutil.copytree(src, dst, symlinks=True)
        shutil.rmtree(src)
        with open(ctx.filler, "wb") as f:
            try:
                while True:
                    f.write(b"\0" * 65536)
                    f.flush()
            except OSError:
                pass
        os.truncate(ctx.filler, max(0, os.path.getsize(ctx.filler) - self.free))
        ctx.vars[self.var] = dst
        st = os.statvfs(F.SMALL_DISK)
        ctx.notes["free_bytes_before_run"] = st.f_bavail * st.f_frsize


def git_cases():
    out = []

    def s_commit(ctx):
        setup_work_repo(ctx, commit=False)

    def s_push(ctx):
        repo, env = setup_work_repo(ctx)
        bare = os.path.join(ctx.dir, "remote.git")
        git(["init", "-q", "--bare", "-b", "main", bare], ctx.dir, env)
        ctx.vars["remote"] = bare

    def s_fetch(ctx):
        src, env = setup_work_repo(ctx)
        dst = os.path.join(ctx.dir, "clone")
        git(["init", "-q", "-b", "main", dst], ctx.dir, env)
        ctx.vars["clone"] = dst
        ctx.vars["src"] = src

    out.append(Case("git-commit--disk-full-middle", "git", "code tools",
                    "git -C {repo} add . && git -C {repo} commit -q -m 'add files'",
                    "git commit records the staged files in a new commit.", "https://git-scm.com/docs/git-commit",
                    RepoOnFullDisk(16384, "repo"), GitRepoHas("repo"), s_commit, "git --version",
                    label="git add . && git commit -m 'add files'"))
    out.append(Case("git-push--disk-full-middle", "git", "downloads",
                    "git -C {repo} push -q {remote} main",
                    "git push sends the commits to the remote repository.", "https://git-scm.com/docs/git-push",
                    RepoOnFullDisk(16384, "remote"), GitRepoHas("remote", bare=True), s_push, "git --version",
                    label="git push origin main   (the remote repository is on a disk that is nearly full)"))
    out.append(Case("git-pull--disk-full-middle", "git", "downloads",
                    "git -C {clone} pull -q {src} main",
                    "git pull fetches the commits and updates the branch.", "https://git-scm.com/docs/git-pull",
                    RepoOnFullDisk(16384, "clone"), GitRepoHas("clone"), s_fetch, "git --version",
                    label="git pull origin main   (the local repository is on a disk that is nearly full)"))
    return out


ALL_PARTS = [language_cases, shell_cases, verify_cases, git_cases]


def all_cases():
    out = []
    for f in ALL_PARTS:
        out.extend(f())
    return out
