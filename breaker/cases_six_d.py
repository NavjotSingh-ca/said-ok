"""Stage 6 cases, part 4: more compiled and scripted languages, more data and
archive tools (decompressors, join, factor, unexpand), and PDF and image copies.
"""

import bz2
import hashlib
import io
import lzma
import os
import re
import tarfile
import zlib

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, lines_text, write
from cases_more import NOISY, DiskFullDir, compile_once
from cases_six import (COREUTILS, PDF, PDF_LINES, PNG, PNG_PIXELS, SRC_TREE, AllRowsPresent, ppm_pixels,
                       setup_src, setup_with, text_setup)
from cases_six_b import files_setup

SMALL = 8192
TAIL = " the quick brown fox jumps over the lazy dog"

FORTRAN = """program app
  integer :: i
  do i = 0, 4999
    write(*,'(A,I6.6,A)') 'line ', i, '%s'
  end do
end program app
""" % TAIL
PASCAL = """program app;
uses sysutils;
var i: integer;
begin
  for i := 0 to 4999 do
    writeln('line ', Format('%%.6d', [i]), '%s');
end.
""" % TAIL
ADA = """with Ada.Text_IO; use Ada.Text_IO;
procedure App is
   function Pad (N : Natural) return String is
      S : constant String := Natural'Image (N);
      T : constant String := S (S'First + 1 .. S'Last);
   begin
      return (1 .. 6 - T'Length => '0') & T;
   end Pad;
begin
   for I in 0 .. 4999 loop
      Put_Line ("line " & Pad (I) & "%s");
   end loop;
end App;
""" % TAIL
HASKELL = """import Text.Printf
main :: IO ()
main = mapM_ (\\i -> printf "line %%06d%s\\n" (i :: Int)) [0 .. 4999 :: Int]
""" % TAIL
NIM = """import strutils
for i in 0 .. 4999:
  echo "line ", intToStr(i, 6), "%s"
""" % TAIL
GUILE = """(use-modules (ice-9 format))
(do ((i 0 (+ i 1))) ((= i 5000))
  (format #t "line ~6,'0d%s~%%" i))
""" % TAIL
SBCL = """(dotimes (i 5000) (format t "line ~6,'0d%s~%%" i))
""" % TAIL
PROLOG = """:- initialization(main, main).
main :- forall(between(0, 4999, I), format("line ~|~`0t~d~6+%s~n", [I])).
""" % TAIL

LANGS3 = [
    # id, tool, program for the record, command, setup, prepare, promise, url, version, label
    ("fortran-write", "fortran", "gfortran", "./app > {out}", files_setup({}, cache={"fortran": ["app"]}),
     compile_once("fortran", FORTRAN, ("app.f90", ["gfortran", "-O2", "-o", "app", "app.f90"])),
     "write(*, ...) writes each line to standard output.", "https://gcc.gnu.org/onlinedocs/gfortran/",
     "gfortran --version | head -1", "./app > out.txt   (a Fortran program that prints with write)"),
    ("pascal-writeln", "pascal", "fpc", "./app > {out}", files_setup({}, cache={"pascal": ["app"]}),
     compile_once("pascal", PASCAL, ("app.pas", ["fpc", "-O2", "-v0", "app.pas"])),
     "writeln writes each line to standard output.", "https://www.freepascal.org/docs-html/rtl/system/writeln.html",
     "fpc -iV", "./app > out.txt   (a Free Pascal program that prints with writeln)"),
    ("ada-put-line", "ada", "gnatmake", "./app > {out}", files_setup({}, cache={"ada": ["app"]}),
     compile_once("ada", ADA, ("app.adb", ["gnatmake", "-q", "-O2", "app.adb"])),
     "Put_Line writes each line to standard output.", "https://gcc.gnu.org/onlinedocs/gnat_rm/",
     "gnatmake --version | head -1", "./app > out.txt   (an Ada program that prints with Put_Line)"),
    ("haskell-printf", "haskell", "ghc", "./app > {out}", files_setup({}, cache={"haskell": ["app"]}),
     compile_once("haskell", HASKELL, ("Main.hs", ["ghc", "-v0", "-O0", "-o", "app", "Main.hs"])),
     "printf writes each line to standard output.", "https://hackage.haskell.org/package/base/docs/Text-Printf.html",
     "ghc --version", "./app > out.txt   (a Haskell program that prints with printf)"),
    ("nim-echo", "nim", "nim", "./app > {out}", files_setup({}, cache={"nim": ["app"]}),
     compile_once("nim", NIM, ("app.nim", ["nim", "c", "-d:release", "--hints:off", "--nimcache:nimcache", "-o:app", "app.nim"])),
     "echo writes each line to standard output.", "https://nim-lang.org/docs/system.html#echo%2Cvarargs%5Btyped%2C%5D",
     "nim --version | head -1", "./app > out.txt   (a Nim program that prints with echo)"),
    ("guile-format", "guile", "guile", "guile app.scm > {out}", files_setup({"app.scm": GUILE}), None,
     "format #t writes each line to standard output.", "https://www.gnu.org/software/guile/manual/html_node/Formatted-Output.html",
     "guile --version | head -1", "guile app.scm > out.txt   (app.scm prints with format)"),
    ("sbcl-format", "lisp", "sbcl", "sbcl --script app.lisp > {out}", files_setup({"app.lisp": SBCL}), None,
     "format t writes each line to standard output.", "https://www.sbcl.org/manual/",
     "sbcl --version", "sbcl --script app.lisp > out.txt   (app.lisp prints with format)"),
    ("swipl-format", "prolog", "swipl", "swipl app.pl > {out}", files_setup({"app.pl": PROLOG}), None,
     "format/2 writes each line to standard output.", "https://www.swi-prolog.org/pldoc/man?predicate=format/2",
     "swipl --version", "swipl app.pl > out.txt   (app.pl prints with format)"),
]


def language_cases():
    out = []
    for cid, tool, prog, cmd, setup, prepare, promise, url, ver, label in LANGS3:
        for fault in (F.DevFull(), F.DiskFull(SMALL)):
            cures = []
            if cid in ("fortran-write", "nim-echo"):
                cures = [Cure("set -o pipefail; ./app | cat > {out}", "set -o pipefail, and pipe through cat, which reports write errors")]
            c = Case("%s--%s" % (cid, fault.id), tool, "languages", cmd, promise, url, fault,
                     C.OutputEquals(), setup, ver, out="out.txt", label=label, prepare=prepare, programs=[prog], cures=cures)
            if tool == "guile":
                c.env = {"GUILE_AUTO_COMPILE": "0"}
            out.append(c)
    return out


# ---------------------------------------------------------------- more data and archive tools

def factors(n):
    out, d = [], 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    if n > 1:
        out.append(n)
    return out


FACTOR_OUT = b"".join(("%d: %s\n" % (n, " ".join(map(str, factors(n))))).encode() for n in range(2, 20002))
JOIN_A = b"".join(b"k%05d left\n" % i for i in range(5000))
JOIN_B = b"".join(b"k%05d right\n" % i for i in range(5000))
JOIN_OUT = b"".join(b"k%05d left right\n" % i for i in range(5000))
SPACED = b"".join(b"        line %05d\n" % i for i in range(8000))
TABBED = b"".join(b"\tline %05d\n" % i for i in range(8000))
ECHO_ARGS = " ".join(str(i) for i in range(1, 30001)).encode() + b"\n"


def zstd_compress(b):
    import zstandard
    return zstandard.ZstdCompressor().compress(b)


def lz4_compress(b):
    import lz4.frame
    return lz4.frame.compress(b)


def lazy_setup(name, make):
    """Input made inside the container (the zstd and lz4 libraries are only there)."""
    def setup(ctx):
        write(os.path.join(ctx.dir, name), make(NOISY))
        ctx.expected = NOISY
    return setup


TOOLS = [
    # id, tool, command, setup, promise, url, version, out, faults
    ("sha512sum", "sha512sum", "sha512sum data.txt > {out}", text_setup(hashlib.sha512(TEXT).hexdigest().encode() + b"  data.txt\n"),
     "sha512sum prints the checksum of the file.", COREUTILS + "sha2-utilities.html", "sha512sum --version | head -1", "sums.txt", "dev full"),
    ("sha1sum", "sha1sum", "sha1sum data.txt > {out}", text_setup(hashlib.sha1(TEXT).hexdigest().encode() + b"  data.txt\n"),
     "sha1sum prints the checksum of the file.", COREUTILS + "sha1sum-invocation.html", "sha1sum --version | head -1", "sums.txt", "dev full"),
    ("join", "join", "join a.txt b.txt > {out}", setup_with({"a.txt": JOIN_A, "b.txt": JOIN_B}, JOIN_OUT),
     "join writes the lines of both files that share a key.", COREUTILS + "join-invocation.html", "join --version | head -1", "out.txt", "dev middle"),
    ("factor", "factor", "seq 2 20001 | factor > {out}", setup_with({}, FACTOR_OUT),
     "factor prints the prime factors of each number.", COREUTILS + "factor-invocation.html", "factor --version | head -1", "out.txt", "dev middle"),
    ("unexpand", "unexpand", "unexpand data.txt > {out}", setup_with({"data.txt": SPACED}, TABBED),
     "unexpand writes the file with leading spaces changed to tabs.", COREUTILS + "unexpand-invocation.html", "unexpand --version | head -1", "out.txt", "dev middle"),
    ("echo-bin", "echo", "/bin/echo $(seq 30000) > {out}", setup_with({}, ECHO_ARGS),
     "echo writes its arguments.", COREUTILS + "echo-invocation.html", "/bin/echo --version | head -1", "out.txt", "dev middle"),
    ("base64-d", "base64", "base64 -d data.b64 > {out}", setup_with({"data.b64": __import__("base64").encodebytes(TEXT)}, TEXT),
     "base64 -d writes the decoded data.", COREUTILS + "base64-invocation.html", "base64 --version | head -1", "out.txt", "dev middle"),
    ("bzcat", "bzcat", "bzcat data.txt.bz2 > {out}", setup_with({"data.txt.bz2": bz2.compress(TEXT)}, TEXT),
     "bzcat writes the uncompressed data.", "https://sourceware.org/bzip2/manual/manual.html", "bzip2 --version 2>&1 | head -1", "out.txt", "dev middle"),
    ("xzcat", "xzcat", "xzcat data.txt.xz > {out}", setup_with({"data.txt.xz": lzma.compress(TEXT)}, TEXT),
     "xzcat writes the uncompressed data.", "https://man7.org/linux/man-pages/man1/xz.1.html", "xz --version | head -1", "out.txt", "dev middle"),
    ("zstd-d", "zstd", "zstd -q -d -c data.txt.zst > {out}", lazy_setup("data.txt.zst", zstd_compress),
     "zstd -d -c writes the uncompressed data.", "https://facebook.github.io/zstd/zstd_manual.html", "zstd --version", "out.txt", "dev middle"),
    ("lz4-d", "lz4", "lz4 -q -d -c data.txt.lz4 > {out}", lazy_setup("data.txt.lz4", lz4_compress),
     "lz4 -d -c writes the uncompressed data.", "https://manpages.ubuntu.com/manpages/noble/man1/lz4.1.html", "lz4 --version", "out.txt", "dev middle"),
    ("bat-plain", "bat", "batcat --plain --paging=never data.txt > {out}", text_setup(TEXT),
     "bat prints the file.", "https://github.com/sharkdp/bat#usage", "batcat --version", "out.txt", "dev middle"),
    ("fd-list", "fd", "fdfind --type f . files | sort > {out}", None,
     "fd lists the files it finds.", "https://github.com/sharkdp/fd#how-to-use", "fdfind --version", "list.txt", "middle"),
]


def setup_files_list(ctx):
    d = os.path.join(ctx.dir, "files")
    os.mkdir(d)
    names = ["f%05d.txt" % i for i in range(3000)]
    for n in names:
        open(os.path.join(d, n), "wb").close()
    ctx.expected = "".join("files/%s\n" % n for n in sorted(names)).encode()


def tool_cases():
    out = []
    for cid, tool, cmd, setup, promise, url, ver, name, faults in TOOLS:
        programs = None
        if cid == "fd-list":
            setup, programs = setup_files_list, ["fdfind", "sort"]
        elif cid == "factor":
            programs = ["seq", "factor"]
        elif cid == "bat-plain":
            programs = ["batcat"]
        elif cid == "echo-bin":
            programs = ["echo", "seq"]
        elif cid in ("zstd-d", "lz4-d", "bzcat", "xzcat"):
            programs = [cmd.split()[0]]
        for f in faults.split():
            fault = {"dev": F.DevFull, "full": lambda: F.DiskFull(0), "middle": lambda: F.DiskFull(SMALL)}[f]()
            out.append(Case("%s--%s" % (cid, fault.id), tool, "data" if cid not in ("bzcat", "xzcat", "zstd-d", "lz4-d") else "archives",
                            cmd, promise, url, fault, C.OutputEquals(), setup, ver, out=name, programs=programs))
    # tar with xz and bzip2, onto a nearly full disk
    def tar_read(mode):
        def dec(b):
            t = tarfile.open(fileobj=io.BytesIO(b), mode=mode)
            files = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
            return b"".join(n.encode() + b"\0" + hashlib.sha256(d).hexdigest().encode() + b"\n" for n, d in sorted(files.items()))
        return dec
    canon = b"".join(n.encode() + b"\0" + hashlib.sha256(d).hexdigest().encode() + b"\n" for n, d in sorted(NOISY_TREE.items()))

    def s_noisy_tree(ctx):
        for rel, data in NOISY_TREE.items():
            write(os.path.join(ctx.dir, rel), data)
        ctx.expected = canon
    for cid, flag, mode, name in (("tar-cf-xz", "J", "r:xz", "src.tar.xz"), ("tar-cf-bzip2", "j", "r:bz2", "src.tar.bz2")):
        out.append(Case("%s--disk-full-middle" % cid, "tar", "archives", "tar -c%sf {out} src" % flag,
                        "tar -c%sf writes the compressed archive." % flag, "https://www.gnu.org/software/tar/manual/html_node/gzip.html",
                        F.DiskFull(SMALL), C.OutputEquals(decode=tar_read(mode)), s_noisy_tree, "tar --version | head -1", out=name))
    return out


NOISY_TREE = {"src/part%02d.txt" % i: NOISY[i * 20000:(i + 1) * 20000] for i in range(8)}


# ---------------------------------------------------------------- PDF and image copies

def pdf_text(b):
    """All text in the PDF's content streams, inflating compressed ones (no PDF program used)."""
    chunks = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", b, re.S):
        raw = m.group(1)
        try:
            chunks.append(zlib.decompressobj().decompress(raw))
        except zlib.error:
            chunks.append(raw)
    return b"\n".join(chunks)


class PdfHasRows(AllRowsPresent):
    def __call__(self, ctx, run):
        path = ctx.path("out")
        if path == "/dev/full":
            return False, "%d bytes reached /dev/full (it accepts none)" % C.bytes_reached_dev_full(run["_trace"])
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars["out"]
        text = pdf_text(open(path, "rb").read())
        missing = [t for t in self.tokens if t not in text]
        if missing:
            return False, "%d of %d rows missing from the PDF, first: %r" % (len(missing), len(self.tokens), missing[0])
        return True, "all %d rows are in the PDF" % len(self.tokens)


def png_pixels(b):
    """Decode a PNG with zlib alone (8-bit RGB, any filter)."""
    import struct
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    i, idat, w = 8, b"", None
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        t = b[i + 4:i + 8]
        d = b[i + 8:i + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", d[:10])
            if depth != 8 or ctype != 2:
                raise ValueError("not 8-bit RGB")
        elif t == b"IDAT":
            idat += d
        i += 12 + n
    raw = zlib.decompress(idat)
    stride, bpp = w * 3, 3
    rows, prev, pos = [], bytearray(stride), 0
    while pos < len(raw):
        f = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            up = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + up) & 255
            elif f == 3:
                line[x] = (line[x] + (a + up) // 2) & 255
            elif f == 4:
                p = a + up - c
                pa, pb, pc = abs(p - a), abs(p - up), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (up if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(bytes(line))
        prev = line
    return b"".join(rows)


def doc_cases():
    out = []
    tokens = [l.split(b" the")[0] for l in PDF_LINES]
    for fault in (F.DevFull(), F.DiskFull(0)):
        out.append(Case("qpdf-copy--%s" % fault.id, "qpdf", "media", "qpdf in.pdf {out}",
                        "qpdf writes a copy of the PDF.", "https://qpdf.readthedocs.io/en/stable/cli.html",
                        fault, PdfHasRows(tokens, "rows"), setup_with({"in.pdf": PDF}, None), "qpdf --version | head -1", out="out.pdf",
                        cures=[Cure("set -o pipefail; qpdf in.pdf - | cat > {out}", "set -o pipefail, and pipe through cat (qpdf writes to standard output with -)")]))
    for fault in (F.DevFull(), F.DiskFull(SMALL)):
        out.append(Case("gm-convert--%s" % fault.id, "gm", "media", "gm convert in.png {out}",
                        "gm convert writes the image in the new format.", "https://www.graphicsmagick.org/convert.html",
                        fault, C.OutputEquals(decode=ppm_pixels), setup_with({"in.png": PNG}, PNG_PIXELS),
                        "gm version | head -1", out="out.ppm"))
    out.append(Case("optipng-out--disk-full", "optipng", "media", "optipng -quiet -out {out} in.png",
                    "optipng writes the optimized image.", "https://optipng.sourceforge.net/optipng-0.7.8.man1.html",
                    F.DiskFull(0), C.OutputEquals(decode=png_pixels), setup_with({"in.png": PNG}, PNG_PIXELS),
                    "optipng -v | head -1", out="out.png",
                    cures=[Cure("set -o pipefail; optipng -quiet -stdout in.png | cat > {out}", "set -o pipefail, and pipe through cat (optipng writes to standard output with -stdout)")]))
    return out


ALL_PARTS = [language_cases, tool_cases, doc_cases]


def all_cases():
    out = []
    for f in ALL_PARTS:
        out.extend(f())
    return out
