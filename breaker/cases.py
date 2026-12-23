"""The cases: one command, written the normal way, with one fault.

Placeholders in a command: {url} our local server's address for this run,
{out} the output path (a fault may move it to /dev/full or a full disk).
Every command runs in a new empty folder, through `bash -c`.
"""

import gzip
import io
import json
import os
import tarfile

import checkers as C
import faults as F
from server import Plan


def lines_text(n, prefix="line"):
    return "".join("%s %06d the quick brown fox jumps over the lazy dog\n" % (prefix, i)
                   for i in range(n)).encode()


TEXT = lines_text(5000)                  # about 260 KB
CSV = b"".join(b"%d,item-%d,%d\n" % ((i * 7919) % 5000, i, i * 3) for i in range(5000))


def write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


class Cure:
    """A safer way to write the command, tested under fault and in good runs."""

    def __init__(self, command, label, kind="safer form"):
        self.command, self.label, self.kind = command, label, kind


class Case:
    def __init__(self, id, tool, family, command, promise, promise_url, fault,
                 checker, setup, version, cures=(), time_limit=60, notes="",
                 out="out", programs=None, label=None, shell="bash", prepare=None):
        self._programs = programs
        self.shell = shell
        self.prepare = prepare
        self.label = label
        self.id = id
        self.tool = tool
        self.family = family
        self.command = command
        self.promise = promise
        self.promise_url = promise_url
        self.fault = fault
        self.checker = checker
        self.setup = setup
        self.version = version
        self.cures = list(cures)
        self.time_limit = time_limit
        self.notes = notes
        self.out = out

    def programs(self):
        """The programs this case runs, so the record can say which file each one is."""
        return self._programs or [self.tool.split()[0]]

    @property
    def repeats(self):
        return 30 if self.fault.timing else 5


# ---------------------------------------------------------------- setups

def setup_text(ctx):
    write(os.path.join(ctx.dir, "data.txt"), TEXT)
    ctx.expected = TEXT


def setup_gzip_text(ctx):
    write(os.path.join(ctx.dir, "data.txt"), TEXT)
    ctx.expected = TEXT


def setup_sorted(ctx):
    write(os.path.join(ctx.dir, "data.txt"), CSV)
    ctx.expected = b"".join(sorted(CSV.splitlines(keepends=True)))


def setup_json(ctx):
    value = {"items": [{"id": i, "name": "item %d" % i, "tags": ["a", "b"]} for i in range(3000)]}
    write(os.path.join(ctx.dir, "data.json"), json.dumps(value).encode())
    ctx.expected_value = value


def setup_tree(ctx):
    ctx.tree = {}
    for i in range(20):
        rel = "src/part%02d.txt" % i
        data = lines_text(200, "part%02d" % i)
        write(os.path.join(ctx.dir, rel), data)
        ctx.tree[rel] = data


def setup_binary(ctx):
    data = bytes((i * 31 + (i >> 8)) & 0xFF for i in range(300_000))
    write(os.path.join(ctx.dir, "data.bin"), data)
    ctx.expected = data


def expect(text):
    def setup(ctx):
        ctx.expected = text
    return setup


def serve_file(ctx):
    ctx.expected = TEXT
    plan = Plan(body=TEXT, content_type="text/plain")
    ctx.plans.append(plan)
    ctx.vars["url"] = ctx.server.add(ctx.token, "file.txt", plan)


def serve_targz(ctx):
    buf = io.BytesIO()
    ctx.tree = {}
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for i in range(10):
            rel = "pkg/file%02d.txt" % i
            data = lines_text(300, "file%02d" % i)
            info = tarfile.TarInfo(rel)
            info.size = len(data)
            info.mode = 0o644
            t.addfile(info, io.BytesIO(data))
            ctx.tree[rel] = data
    plan = Plan(body=buf.getvalue(), content_type="application/gzip")
    ctx.plans.append(plan)
    ctx.vars["url"] = ctx.server.add(ctx.token, "pkg.tar.gz", plan)


def setup_logs(ctx):
    ctx.originals = {}
    for i in range(1, 6):
        rel = "logs/app%d.log" % i
        data = lines_text(400, "app%d" % i)
        write(os.path.join(ctx.dir, rel), data)
        ctx.originals[rel] = data


def logs_with_old_archive(ctx):
    """The fault for the log cases: app2.log.gz already exists from an earlier day."""
    write(os.path.join(ctx.dir, "logs/app2.log.gz"), gzip.compress(b"an older archive\n"))


def missing(name):
    """Proof pattern: any call on `name` that failed because it does not exist."""
    return r'^\d+\s+\w+\(.*"' + name.replace(".", r"\.") + r'".*= -1 ENOENT.*$'


def remove_input(name):
    def arrange(ctx):
        os.unlink(os.path.join(ctx.dir, name))
    return arrange


# ---------------------------------------------------------------- the cases

CURL = "https://curl.se/docs/manpage.html"
WGET = "https://www.gnu.org/software/wget/manual/wget.html"
GZIP = "https://www.gnu.org/software/gzip/manual/gzip.html"
BASH_PIPE = "https://www.gnu.org/software/bash/manual/html_node/Pipelines.html"
BASH_LOOP = "https://www.gnu.org/software/bash/manual/html_node/Looping-Constructs.html"
FIND = "https://www.gnu.org/software/findutils/manual/html_mono/find.html"
NODE = "https://nodejs.org/api/console.html#consolelogdata-args"
PY = "https://docs.python.org/3/library/functions.html#print"

NODE_PRINT = "node -e \"for (let i = 0; i < 5000; i++) console.log('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog')\" > {out}"
NODE_WRITE = "node -e \"for (let i = 0; i < 5000; i++) process.stdout.write('line ' + String(i).padStart(6, '0') + ' the quick brown fox jumps over the lazy dog\\n')\" > {out}"
PY_PRINT = "python3 -c \"for i in range(5000): print('line %06d the quick brown fox jumps over the lazy dog' % i)\" > {out}"

CASES = [
    # ---------------- downloads
    Case("curl-o--http-404", "curl", "downloads",
         "curl -s -o {out} {url}",
         "curl -o saves the content at the address into the named file.", CURL + "#-o",
         F.HttpStatus(404), C.OutputEquals(), serve_file, "curl --version | head -1",
         cures=[Cure("curl -sf -o {out} {url}", "add --fail (-f)"),
                Cure("curl -s --fail-with-body -o {out} {url}", "add --fail-with-body")],
         out="file.txt"),
    Case("curl-o--http-500", "curl", "downloads",
         "curl -s -o {out} {url}",
         "curl -o saves the content at the address into the named file.", CURL + "#-o",
         F.HttpStatus(500), C.OutputEquals(), serve_file, "curl --version | head -1",
         cures=[Cure("curl -sf -o {out} {url}", "add --fail (-f)")],
         out="file.txt"),
    Case("curl-o--http-cut", "curl", "downloads",
         "curl -s -o {out} {url}",
         "curl -o saves the content at the address into the named file.", CURL + "#-o",
         F.HttpCut(), C.OutputEquals(), serve_file, "curl --version | head -1",
         out="file.txt"),
    Case("curl-o--disk-full-middle", "curl", "downloads",
         "curl -s -o {out} {url}",
         "curl -o saves the content at the address into the named file.", CURL + "#-o",
         F.DiskFull(8192), C.OutputEquals(), serve_file, "curl --version | head -1",
         out="file.txt"),
    Case("curl-pipe-tar--http-404", "curl", "downloads",
         "curl -sL {url} | tar -xzf -",
         "The archive at the address is downloaded and unpacked into this folder.", CURL + "#-L",
         F.HttpStatus(404), C.TreeEquals(), serve_targz, "curl --version | head -1; tar --version | head -1",
         programs=['curl', 'tar']),
    Case("wget-O--http-404", "wget", "downloads",
         "wget -q -O {out} {url}",
         "wget -O writes the downloaded document to the named file.", WGET + "#Download-Options",
         F.HttpStatus(404), C.OutputEquals(), serve_file, "wget --version | head -1",
         out="file.txt"),
    Case("wget-O--http-cut", "wget", "downloads",
         "wget -q -O {out} {url}",
         "wget -O writes the downloaded document to the named file.", WGET + "#Download-Options",
         F.HttpCut(), C.OutputEquals(), serve_file, "wget --version | head -1",
         out="file.txt", time_limit=600),

    # ---------------- archives and copies
    Case("gzip-c--dev-full", "gzip", "archives",
         "gzip -c data.txt > {out}",
         "gzip -c writes the compressed data to standard output.", GZIP + "#Invoking-gzip",
         F.DevFull(), C.OutputEquals(decode=C.gunzip), setup_gzip_text, "gzip --version | head -1",
         out="data.txt.gz"),
    Case("gzip-c--disk-full-middle", "gzip", "archives",
         "gzip -c data.txt > {out}",
         "gzip -c writes the compressed data to standard output.", GZIP + "#Invoking-gzip",
         F.DiskFull(8192), C.OutputEquals(decode=C.gunzip), setup_gzip_text, "gzip --version | head -1",
         out="data.txt.gz"),
    Case("tar-czf--disk-full-middle", "tar", "archives",
         "tar -czf {out} src",
         "tar -czf creates a gzip-compressed archive file holding the named files.",
         "https://www.gnu.org/software/tar/manual/html_node/Basic-tar-Operations.html",
         F.DiskFull(8192), C.TarHolds(), setup_tree, "tar --version | head -1",
         out="src.tar.gz"),
    Case("cp--disk-full-middle", "cp", "archives",
         "cp data.bin {out}",
         "cp copies the file to the destination.",
         "https://www.gnu.org/software/coreutils/manual/html_node/cp-invocation.html",
         F.DiskFull(8192), C.OutputEquals(), setup_binary, "cp --version | head -1",
         out="copy.bin"),

    # ---------------- data tools
    Case("sort-o--disk-full-middle", "sort", "data",
         "sort data.txt -o {out}",
         "sort -o writes the sorted lines to the named file.",
         "https://www.gnu.org/software/coreutils/manual/html_node/sort-invocation.html",
         F.DiskFull(8192), C.OutputEquals(), setup_sorted, "sort --version | head -1",
         out="sorted.txt"),
    Case("jq--dev-full", "jq", "data",
         "jq . data.json > {out}",
         "jq writes the result of the filter to standard output.", "https://jqlang.org/manual/",
         F.DevFull(), C.JsonEquals(), setup_json, "jq --version",
         out="pretty.json"),

    # ---------------- programming languages printing
    Case("node-console-log--dev-full", "node", "languages",
         NODE_PRINT,
         "console.log prints each line to standard output.", NODE,
         F.DevFull(), C.OutputEquals(), expect(TEXT), "node --version",
         cures=[Cure(NODE_WRITE, "use process.stdout.write instead of console.log"),
                Cure(NODE_PRINT + " && test -s {out}", "check that the file is not empty", "check")],
         out="out.txt",
         label='node app.js > out.txt   (app.js prints with console.log)'),
    Case("node-console-log--disk-full-middle", "node", "languages",
         NODE_PRINT,
         "console.log prints each line to standard output.", NODE,
         F.DiskFull(8192), C.OutputEquals(), expect(TEXT), "node --version",
         cures=[Cure(NODE_WRITE, "use process.stdout.write instead of console.log"),
                Cure(NODE_PRINT + " && test -s {out}", "check that the file is not empty", "check")],
         out="out.txt",
         label='node app.js > out.txt   (app.js prints with console.log)'),
    Case("python3-print--dev-full", "python3", "languages",
         PY_PRINT,
         "print writes each line to standard output.", PY,
         F.DevFull(), C.OutputEquals(), expect(TEXT), "python3 --version",
         out="out.txt",
         label='python3 app.py > out.txt   (app.py prints with print)'),
    Case("python3-print--disk-full-middle", "python3", "languages",
         PY_PRINT,
         "print writes each line to standard output.", PY,
         F.DiskFull(8192), C.OutputEquals(), expect(TEXT), "python3 --version",
         out="out.txt",
         label='python3 app.py > out.txt   (app.py prints with print)'),
    Case("bash-printf--dev-full", "bash", "shell",
         "printf 'line %06d the quick brown fox jumps over the lazy dog\\n' $(seq 0 4999) > {out}",
         "printf writes the formatted lines to standard output.",
         "https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html",
         F.DevFull(), C.OutputEquals(), expect(TEXT), "bash --version | head -1",
         out="out.txt",
         programs=['bash'],
         label="printf '...\\\\n' $(seq 0 4999) > out.txt"),

    # ---------------- shell: pipes, loops, find -exec, xargs
    Case("pipe-cat-gzip--step-fails", "bash pipe", "shell",
         "cat data.txt | gzip > data.txt.gz",
         "The pipeline compresses data.txt into data.txt.gz.", BASH_PIPE,
         F.StepFails("cat", "its input file is missing", remove_input("data.txt"),
                     missing("data.txt")),
         C.OutputEquals(decode=C.gunzip), setup_gzip_text, "bash --version | head -1",
         cures=[Cure("set -o pipefail; cat data.txt | gzip > data.txt.gz", "set -o pipefail"),
                Cure("gzip -c data.txt > data.txt.gz", "no pipe: gzip -c reads the file itself")],
         out="data.txt.gz",
         programs=['bash', 'cat', 'gzip']),
    Case("pipe-cat-sort--step-fails", "bash pipe", "shell",
         "cat data.txt | sort > sorted.txt",
         "The pipeline writes the sorted lines of data.txt to sorted.txt.", BASH_PIPE,
         F.StepFails("cat", "its input file is missing", remove_input("data.txt"),
                     missing("data.txt")),
         C.OutputEquals(), setup_sorted, "bash --version | head -1",
         cures=[Cure("set -o pipefail; cat data.txt | sort > sorted.txt", "set -o pipefail"),
                Cure("sort data.txt > sorted.txt", "no pipe: sort reads the file itself")],
         out="sorted.txt",
         programs=['bash', 'cat', 'sort']),
    Case("find-exec-semicolon--step-fails", "find", "shell",
         "find logs -name '*.log' -exec gzip {} \\;",
         "Every .log file under logs is compressed with gzip.", FIND + "#Single-File",
         F.StepFails("gzip", "logs/app2.log.gz already exists from an earlier day", logs_with_old_archive),
         C.AllGzipped(), setup_logs, "find --version | head -1; gzip --version | head -1",
         cures=[Cure("find logs -name '*.log' -exec gzip {} +", "end -exec with + instead of \\;")],
         programs=['find', 'gzip']),
    Case("for-loop-gzip--step-fails", "bash for loop", "shell",
         "for f in logs/*.log; do gzip \"$f\"; done",
         "Every .log file in logs is compressed with gzip.", BASH_LOOP,
         F.StepFails("gzip", "logs/app2.log.gz already exists from an earlier day", logs_with_old_archive),
         C.AllGzipped(), setup_logs, "bash --version | head -1; gzip --version | head -1",
         cures=[Cure("set -e; for f in logs/*.log; do gzip \"$f\"; done", "set -e before the loop"),
                Cure("for f in logs/*.log; do gzip \"$f\" || exit 1; done", "add || exit 1 inside the loop")],
         programs=['bash', 'gzip']),
    Case("xargs-gzip--step-fails", "xargs", "shell",
         "find logs -name '*.log' | xargs gzip",
         "Every .log file under logs is compressed with gzip.",
         "https://www.gnu.org/software/findutils/manual/html_node/find_html/Invoking-xargs.html",
         F.StepFails("gzip", "logs/app2.log.gz already exists from an earlier day", logs_with_old_archive),
         C.AllGzipped(), setup_logs, "xargs --version | head -1; gzip --version | head -1",
         programs=['find', 'xargs', 'gzip']),
]

BY_ID = {c.id: c for c in CASES}
