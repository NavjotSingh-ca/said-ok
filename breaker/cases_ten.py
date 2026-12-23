"""Stage 10 cases: faults from the plan that were not tried yet.

- the server answers 403 or 429 instead of the file;
- the server answers 200 with a login page instead of the file;
- a file size limit (ulimit -f) stops the output part way;
- too few file descriptors (ulimit -n) for a command that opens many files.

Each case reuses an existing case (same command, setup and checker) with the new
fault, so a result can be compared with the earlier ones directly.
"""

import copy
import os

import checkers as C
import faults as F
from cases import Case, write


class LoginPage200(F.Fault):
    """The server answers 200 OK with a login page, as a site does when a session ran out."""
    needs_trace = False
    id = "http-login-page"
    description = ("Our local server answers 200 OK with an HTML sign-in page instead of the file, "
                   "as many sites do when a session or link has run out.")
    PAGE = (b"<!doctype html><html><head><title>Sign in</title></head><body>"
            b"<form method=post action=/login><label>Email <input name=email></label>"
            b"<label>Password <input type=password name=pw></label><button>Sign in</button>"
            b"</form></body></html>\n")

    def apply(self, ctx):
        for plan in F.targets(ctx):
            plan.body = self.PAGE
            plan.content_type = "text/html; charset=utf-8"

    def proof(self, ctx, run):
        ev = [e for p in ctx.plans for e in p.log
              if e.get("event") == "sent-ok" and e.get("sent") == len(self.PAGE)]
        return bool(ev), ["sent the sign-in page with 200: %s" % e for e in ev[:3]]


class ShellLimit(F.Fault):
    """A limit set with ulimit in the shell that runs the command."""

    def __init__(self, flag, value, fid, description, evidence):
        self.flag, self.value, self.id, self.description, self.evidence = flag, value, fid, description, evidence

    def apply(self, ctx):
        ctx.command_prefix = "ulimit -%s %d; " % (self.flag, self.value)

    def proof(self, ctx, run):
        # For the size limit, only failures on the command's own files count, not on a runtime's
        # own files (the JVM writes a performance file under /tmp). Any EMFILE counts: every open
        # failed for lack of descriptors, and some strace builds print relative paths only.
        lines = F._lines(run["_trace"], self.evidence)
        if self.flag == "f":
            lines = [l for l in lines if ctx.dir in l or "killed by" in l]
        return bool(lines), lines[:3]


def file_size_limit():
    return ShellLimit("f", 16, "file-size-limit",
                      "A file size limit of 16 KiB is set (ulimit -f 16), smaller than the output.",
                      r"^.*(= -1 EFBIG|\+\+\+ killed by SIGXFSZ).*$")


def open_files_limit():
    return ShellLimit("n", 12, "open-files-limit",
                      "Only 12 open files are allowed (ulimit -n 12), fewer than the command needs.",
                      r"^.*= -1 EMFILE.*$")


HTTP_BASES = ["curl-o--http-404", "curl-remote-name--http-404", "wget-O--http-404", "curl-pipe-tar--http-404",
              "wget-qO-pipe-tar--http-404", "curl-fsSL-pipe-bash--http-404", "curl-sSL-pipe-sh--http-404",
              "aria2c--http-404"]
SIZE_BASES = ["python3-print--dev-full", "node-console-log--dev-full", "go-printf--dev-full", "java-printf--dev-full",
              "c-printf--dev-full", "cpp-cout--dev-full", "ruby-puts--dev-full", "php-echo--dev-full",
              "perl-printf--dev-full", "rust-println--dev-full", "tar-c-stdout--dev-full",
              "cat--dev-full", "jq--dev-full"]
# Commands that keep many files open at the same time (most tools open one file after another,
# and then a limit of 12 never bites; a first try with such tools gave "Not a test" for all).
MANY = {"part%02d.txt" % i: b"".join(b"%02d-%05d\n" % (i, j) for j in range(400)) for i in range(30)}


def setup_many(ctx, expected):
    for n, d in MANY.items():
        write(os.path.join(ctx.dir, "parts", n), d)
    ctx.expected = expected


def paste_expected():
    cols = [d.splitlines() for _, d in sorted(MANY.items())]
    return b"".join(b"\t".join(row) + b"\n" for row in zip(*cols))


def sort_m_expected():
    return b"".join(sorted(l for d in MANY.values() for l in d.splitlines(keepends=True)))


def tee_expected():
    return b"".join(b"%d\n" % i for i in range(1, 5001))


MANY_FORMS = [
    ("paste-many", "paste", "paste parts/*.txt > {out}", paste_expected,
     "paste writes the files' lines side by side.", "https://www.gnu.org/software/coreutils/manual/html_node/paste-invocation.html",
     "paste --version | head -1"),
    ("sort-m-many", "sort", "sort -m parts/*.txt > {out}", sort_m_expected,
     "sort -m merges sorted files into one sorted output.", "https://www.gnu.org/software/coreutils/manual/html_node/sort-invocation.html",
     "sort --version | head -1"),
    ("tee-many", "tee", "seq 1 5000 | tee copy01 copy02 copy03 copy04 copy05 copy06 copy07 copy08 copy09 copy10 copy11 copy12 copy13 copy14 copy15 {out} > /dev/null",
     tee_expected, "tee writes its input to every file named.",
     "https://www.gnu.org/software/coreutils/manual/html_node/tee-invocation.html", "tee --version | head -1"),
    ("python3-open-many", "python3", "python3 -c \"import glob; fs=[open(p) for p in sorted(glob.glob('parts/*.txt'))]; print(''.join(f.read() for f in fs), end='')\" > {out}",
     lambda: b"".join(d for _, d in sorted(MANY.items())), "The program reads every file and prints their contents.",
     "https://docs.python.org/3/library/functions.html#open", "python3 --version"),
]


def many_cases():
    out = []
    for cid, tool, cmd, exp, promise, url, ver in MANY_FORMS:
        c = Case("%s--open-files-limit" % cid, tool, "data", cmd, promise, url, open_files_limit(),
                 C.OutputEquals(), (lambda ctx, exp=exp: setup_many(ctx, exp())), ver, out="out.txt",
                 programs=[tool] if tool != "tee" else ["tee", "seq"])
        out.append(c)
    return out


def clone(by_id, base_id, fault):
    base = by_id[base_id]
    c = copy.copy(base)
    c.id = "%s--%s" % (base_id.split("--")[0], fault.id)
    c.fault = fault
    c.cures = list(base.cures)
    return c


def all_cases(by_id):
    out = []
    for b in HTTP_BASES:
        for fault in (F.HttpStatus(403), F.HttpStatus(429), LoginPage200()):
            out.append(clone(by_id, b, fault))
    for b in SIZE_BASES:
        out.append(clone(by_id, b, file_size_limit()))
    out.extend(many_cases())
    return out
