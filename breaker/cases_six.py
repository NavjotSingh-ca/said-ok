"""Stage 6 cases, part 1: more data tools, archives, media, file operations,
in-place edits, shells and shell forms, and checksum checks.

As everywhere, the checker never uses the tested tool. Expected results are
computed here in Python from the same input. Where a computed expectation is
wrong, the good runs fail and nothing is published (METHOD.md rule 1).
"""

import base64
import hashlib
import io
import os
import struct
import tarfile
import wave
import zlib

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, lines_text, write
from cases_more import NOISY, DiskFullDir, DirTreeEquals, with_outdir

LINES = TEXT.splitlines(keepends=True)
BARE = [l[:-1] for l in LINES]
COREUTILS = "https://www.gnu.org/software/coreutils/manual/html_node/"
SMALL = 8192          # free bytes for "disk-full-middle"
PIPE_CURE = "set -o pipefail, and pipe through cat, which reports write errors"


def per_line(fn):
    return b"".join(fn(l) + b"\n" for l in BARE)


def od_hex(data):
    out = []
    for i in range(0, len(data), 16):
        out.append(b"".join(b" %02x" % c for c in data[i:i + 16]) + b"\n")
    return b"".join(out)


def b32_wrapped(data):
    enc = base64.b32encode(data)
    return b"".join(enc[i:i + 76] + b"\n" for i in range(0, len(enc), 76))


def b64_wrapped(data, width):
    enc = base64.b64encode(data)
    return b"".join(enc[i:i + width] + b"\n" for i in range(0, len(enc), width))


def fold20(l):
    return b"\n".join(l[i:i + 20] for i in range(0, len(l), 20)) if l else b""


SEQ = b"".join(b"%d\n" % i for i in range(1, 60001))
CSV_ROWS = [(i, "item-%d" % i, i * 3) for i in range(4000)]
CSV_TEXT = ("id,name,price\n" + "".join("%d,%s,%d\n" % r for r in CSV_ROWS)).encode()
TEMPLATE = TEXT.replace(b"fox", b"$ANIMAL")
MD_TEXT = b"".join(b"Paragraph %05d says the quick brown fox jumps.\n\n" % i for i in range(1500))


def setup_with(files, expected):
    def setup(ctx):
        for name, data in files.items():
            write(os.path.join(ctx.dir, name), data)
        ctx.expected = expected
    return setup


def text_setup(expected):
    return setup_with({"data.txt": TEXT}, expected)


# id, tool, command, setup, promise, url, version, output name, faults ("dev", "full", "middle")
DATA = [
    ("wc-l", "wc", "wc -l < data.txt > {out}", text_setup(b"5000\n"),
     "wc -l prints the number of lines.", COREUTILS + "wc-invocation.html", "wc --version | head -1", "out.txt", "dev full"),
    ("nl", "nl", "nl -ba data.txt > {out}", text_setup(b"".join(b"%6d\t" % (i + 1) + l for i, l in enumerate(LINES))),
     "nl writes the lines with line numbers.", COREUTILS + "nl-invocation.html", "nl --version | head -1", "out.txt", "dev middle"),
    ("fold", "fold", "fold -w 20 data.txt > {out}", text_setup(per_line(fold20)),
     "fold wraps each line at the given width.", COREUTILS + "fold-invocation.html", "fold --version | head -1", "out.txt", "dev middle"),
    ("rev", "rev", "rev data.txt > {out}", text_setup(per_line(lambda l: l[::-1])),
     "rev writes each line with its characters reversed.", "https://man7.org/linux/man-pages/man1/rev.1.html", "rev --version", "out.txt", "dev middle"),
    ("tac", "tac", "tac data.txt > {out}", text_setup(b"".join(reversed(LINES))),
     "tac writes the lines in reverse order.", COREUTILS + "tac-invocation.html", "tac --version | head -1", "out.txt", "dev middle"),
    ("od", "od", "od -An -v -tx1 data.txt > {out}", text_setup(od_hex(TEXT)),
     "od writes the bytes of the file in the chosen format.", COREUTILS + "od-invocation.html", "od --version | head -1", "out.txt", "dev middle"),
    ("sha256sum", "sha256sum", "sha256sum data.txt > {out}", text_setup(hashlib.sha256(TEXT).hexdigest().encode() + b"  data.txt\n"),
     "sha256sum prints the checksum of the file.", COREUTILS + "sha2-utilities.html", "sha256sum --version | head -1", "sums.txt", "dev full"),
    ("md5sum", "md5sum", "md5sum data.txt > {out}", text_setup(hashlib.md5(TEXT).hexdigest().encode() + b"  data.txt\n"),
     "md5sum prints the checksum of the file.", COREUTILS + "md5sum-invocation.html", "md5sum --version | head -1", "sums.txt", "dev full"),
    ("b2sum", "b2sum", "b2sum data.txt > {out}", text_setup(hashlib.blake2b(TEXT).hexdigest().encode() + b"  data.txt\n"),
     "b2sum prints the checksum of the file.", COREUTILS + "b2sum-invocation.html", "b2sum --version | head -1", "sums.txt", "dev full"),
    ("comm", "comm", "comm -12 data.txt data.txt > {out}", text_setup(TEXT),
     "comm -12 prints the lines found in both files.", COREUTILS + "comm-invocation.html", "comm --version | head -1", "out.txt", "dev middle"),
    ("seq", "seq", "seq 60000 > {out}", setup_with({}, SEQ),
     "seq prints the numbers, one per line.", COREUTILS + "seq-invocation.html", "seq --version | head -1", "out.txt", "dev middle"),
    ("yes-head", "head", "yes | head -n 60000 > {out}", setup_with({}, b"y\n" * 60000),
     "head prints the first lines it reads.", COREUTILS + "head-invocation.html", "head --version | head -1", "out.txt", "dev middle"),
    ("expand", "expand", "expand data.txt > {out}", text_setup(TEXT),
     "expand writes the file with tabs changed to spaces.", COREUTILS + "expand-invocation.html", "expand --version | head -1", "out.txt", "dev middle"),
    ("sort-r", "sort", "sort -r data.txt > {out}", text_setup(b"".join(sorted(LINES, reverse=True))),
     "sort -r writes the lines in reverse order.", COREUTILS + "sort-invocation.html", "sort --version | head -1", "out.txt", "dev middle"),
    ("cat-two", "cat", "cat data.txt data.txt > {out}", text_setup(TEXT + TEXT),
     "cat writes the files one after the other.", COREUTILS + "cat-invocation.html", "cat --version | head -1", "out.txt", "middle"),
    ("tr-d", "tr", "tr -d 'aeiou' < data.txt > {out}", text_setup(TEXT.translate(None, b"aeiou")),
     "tr -d writes the text without the given characters.", COREUTILS + "tr-invocation.html", "tr --version | head -1", "out.txt", "middle"),
    ("base32", "base32", "base32 data.txt > {out}", text_setup(b32_wrapped(TEXT)),
     "base32 writes the encoded file.", COREUTILS + "base32-invocation.html", "base32 --version | head -1", "out.txt", "dev middle"),
    ("openssl-base64", "openssl", "openssl base64 -in data.txt > {out}", text_setup(b64_wrapped(TEXT, 64)),
     "openssl base64 writes the encoded file.", "https://docs.openssl.org/3.0/man1/openssl-enc/", "openssl version", "out.txt", "dev middle"),
    ("openssl-dgst", "openssl", "openssl dgst -sha256 -r data.txt > {out}", text_setup(hashlib.sha256(TEXT).hexdigest().encode() + b" *data.txt\n"),
     "openssl dgst prints the checksum of the file.", "https://docs.openssl.org/3.0/man1/openssl-dgst/", "openssl version", "out.txt", "dev full"),
    ("envsubst", "envsubst", "ANIMAL=fox envsubst < data.txt > {out}", setup_with({"data.txt": TEMPLATE}, TEXT),
     "envsubst writes the text with the variables filled in.", "https://www.gnu.org/software/gettext/manual/html_node/envsubst-Invocation.html",
     "envsubst --version | head -1", "out.txt", "dev middle"),
    ("awk-print-to-file", "awk", "awk '{print > \"{out}\"}' data.txt", text_setup(TEXT),
     "awk's print > file writes each line to the named file.", "https://www.gnu.org/software/gawk/manual/html_node/Redirection.html",
     "awk --version | head -1", "out.txt", "dev middle"),
    ("tee-a", "tee", "tee -a {out} < data.txt > /dev/null", text_setup(TEXT),
     "tee -a appends its input to the named file.", COREUTILS + "tee-invocation.html", "tee --version | head -1", "out.txt", "dev middle"),
    ("echo-append", "bash echo", "echo 'one more line' >> {out}", setup_with({}, b"one more line\n"),
     "echo appends the line to the file.", "https://www.gnu.org/software/bash/manual/html_node/Redirections.html",
     "bash --version | head -1", "out.txt", "dev full"),
    ("rg", "rg", "rg --no-filename fox data.txt > {out}", text_setup(TEXT),
     "rg prints the lines that match.", "https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md", "rg --version | head -1", "out.txt", "dev middle"),
    ("mlr-csv-cat", "mlr", "mlr --csv cat data.csv > {out}", setup_with({"data.csv": CSV_TEXT}, CSV_TEXT),
     "mlr --csv cat writes the records.", "https://miller.readthedocs.io/en/latest/reference-verbs/#cat", "mlr --version", "out.csv", "dev middle"),
    ("csvcut", "csvcut", "csvcut -c id,price data.csv > {out}",
     setup_with({"data.csv": CSV_TEXT}, ("id,price\n" + "".join("%d,%d\n" % (a, c) for a, b, c in CSV_ROWS)).encode()),
     "csvcut writes the chosen columns.", "https://csvkit.readthedocs.io/en/latest/scripts/csvcut.html", "csvcut --version", "out.csv", "dev middle"),
    ("datamash-sum", "datamash", "datamash -t, -H sum 3 < data.csv > {out}",
     setup_with({"data.csv": CSV_TEXT}, ("sum(price)\n%d\n" % sum(r[2] for r in CSV_ROWS)).encode()),
     "datamash prints the sum of the column.", "https://www.gnu.org/software/datamash/manual/datamash.html", "datamash --version | head -1", "out.txt", "dev full"),
    ("xmllint-format", "xmllint", "xmllint --format data.xml > {out}", None,
     "xmllint --format writes the XML document, indented.", "https://gnome.pages.gitlab.gnome.org/libxml2/xmllint.html", "xmllint --version 2>&1 | head -1", "out.xml", "dev middle"),
    ("xsltproc", "xsltproc", "xsltproc style.xsl data.xml > {out}", None,
     "xsltproc writes the result of the stylesheet.", "https://gnome.pages.gitlab.gnome.org/libxslt/xsltproc.html", "xsltproc --version | head -1", "out.txt", "dev middle"),
    ("zstd-c", "zstd", "zstd -q -c data.txt > {out}", None,
     "zstd -c writes the compressed data to standard output.", "https://facebook.github.io/zstd/zstd_manual.html", "zstd --version", "data.txt.zst", "dev middle"),
    ("lz4-c", "lz4", "lz4 -q -c data.txt > {out}", None,
     "lz4 -c writes the compressed data to standard output.", "https://manpages.ubuntu.com/manpages/noble/man1/lz4.1.html", "lz4 --version", "data.txt.lz4", "dev middle"),
    ("tar-c-stdout", "tar", "tar -cf - src > {out}", None,
     "tar -cf - writes the archive to standard output.", "https://www.gnu.org/software/tar/manual/html_node/file.html", "tar --version | head -1", "src.tar", "dev middle"),
    ("cpio-o", "cpio", "find src -type f | sort | cpio -o --quiet > {out}", None,
     "cpio -o writes an archive of the listed files.", "https://www.gnu.org/software/cpio/manual/cpio.html", "cpio --version | head -1", "src.cpio", "dev middle"),
    ("git-archive", "git", "git -C repo archive --format=tar HEAD > {out}", None,
     "git archive writes an archive of the commit.", "https://git-scm.com/docs/git-archive", "git --version", "repo.tar", "dev middle"),
]

XML = ("<items>" + "".join('<item id="%d"><name>item %d</name></item>' % (i, i) for i in range(2000)) + "</items>").encode()
XSL = b"""<?xml version="1.0"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
<xsl:output method="text"/>
<xsl:template match="/"><xsl:for-each select="items/item"><xsl:value-of select="@id"/>,<xsl:value-of select="name"/><xsl:text>&#10;</xsl:text></xsl:for-each></xsl:template>
</xsl:stylesheet>
"""
SRC_TREE = {"src/part%02d.txt" % i: lines_text(300, "part%02d" % i) for i in range(12)}


def setup_src(ctx):
    for rel, data in SRC_TREE.items():
        write(os.path.join(ctx.dir, rel), data)
    ctx.tree = dict(SRC_TREE)


def setup_repo(ctx):
    import subprocess
    repo = os.path.join(ctx.dir, "repo")
    for rel, data in SRC_TREE.items():
        write(os.path.join(repo, rel), data)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid",
               GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
    for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "."], ["git", "commit", "-q", "-m", "files"]):
        subprocess.run(cmd, cwd=repo, env=env, check=True, capture_output=True)
    ctx.tree = dict(SRC_TREE)


class XmlFormatted:
    """The output is a well-formed XML document with the same items as the input."""

    def __call__(self, ctx, run):
        import xml.etree.ElementTree as ET
        path = ctx.path("out")
        if path == "/dev/full":
            return False, "%d bytes reached /dev/full (it accepts none)" % C.bytes_reached_dev_full(run["_trace"])
        try:
            root = ET.parse(path).getroot()
        except Exception as e:
            return False, "output is not a whole XML document: %s" % type(e).__name__
        n = len(root.findall("item"))
        return (n == 2000), "output holds %d of 2000 items" % n

    def damage(self, ctx):
        C.OutputEquals().damage(ctx)


def archive_reader(kind):
    """A decode function: archive bytes -> canonical bytes of the files inside."""
    def tar_files(b):
        t = tarfile.open(fileobj=io.BytesIO(b))
        files = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
        return canon(files)

    def cpio_files(b):
        # "odc"/"newc": GNU cpio -o writes the binary "bin" format by default; read it.
        files, i = {}, 0
        while i < len(b):
            if b[i:i + 6] == b"070707":   # odc
                namesize = int(b[i + 59:i + 65], 8)
                filesize = int(b[i + 65:i + 76], 8)
                name = b[i + 76:i + 76 + namesize - 1].decode()
                data_start = i + 76 + namesize
                data = b[data_start:data_start + filesize]
                i = data_start + filesize
            elif b[i:i + 6] in (b"070701", b"070702"):   # newc
                namesize = int(b[i + 94:i + 102], 16)
                filesize = int(b[i + 54:i + 62], 16)
                name_start = i + 110
                name = b[name_start:name_start + namesize - 1].decode()
                data_start = (name_start + namesize + 3) & ~3
                data = b[data_start:data_start + filesize]
                i = (data_start + filesize + 3) & ~3
            elif struct.unpack("<H", b[i:i + 2])[0] == 0o070707:   # binary, little endian
                h = struct.unpack("<13H", b[i:i + 26])
                namesize = h[10]
                filesize = (h[11] << 16) | h[12]
                name = b[i + 26:i + 26 + namesize - 1].decode()
                data_start = i + 26 + namesize + (namesize % 2)
                data = b[data_start:data_start + filesize]
                i = data_start + filesize + (filesize % 2)
            else:
                raise ValueError("not a cpio header at %d" % i)
            if name == "TRAILER!!!":
                break
            files[name] = data
        return canon(files)

    return {"tar": tar_files, "cpio": cpio_files}[kind]


def canon(files):
    return b"".join(name.encode() + b"\0" + hashlib.sha256(data).hexdigest().encode() + b"\n"
                    for name, data in sorted(files.items()))


TREE_CANON = canon(SRC_TREE)
def data_cases():
    out = []
    for cid, tool, cmd, setup, promise, url, ver, name, faults in DATA:
        checker = C.OutputEquals()
        programs = None
        if cid == "xmllint-format":
            setup, checker = setup_with({"data.xml": XML}, None), XmlFormatted()
        elif cid == "xsltproc":
            setup = setup_with({"data.xml": XML, "style.xsl": XSL},
                               b"".join(b"%d,item %d\n" % (i, i) for i in range(2000)))
        elif cid == "zstd-c":
            # Checked with the zstandard library (python3-zstandard), not with the zstd program.
            setup, checker = setup_with({"data.txt": NOISY}, NOISY), C.OutputEquals(decode=lambda b: __import__("zstandard").ZstdDecompressor().decompressobj().decompress(b))
        elif cid == "lz4-c":
            # Checked with the lz4 library (python3-lz4), not with the lz4 program.
            setup, checker = setup_with({"data.txt": NOISY}, NOISY), C.OutputEquals(decode=lambda b: __import__("lz4.frame").frame.decompress(b))
        elif cid == "tar-c-stdout":
            setup, checker = setup_with_tree(), C.OutputEquals(decode=archive_reader("tar"))
        elif cid == "cpio-o":
            setup, checker = setup_with_tree(), C.OutputEquals(decode=archive_reader("cpio"))
            programs = ["find", "sort", "cpio"]
        elif cid == "git-archive":
            setup, checker = setup_repo_expect(), C.OutputEquals(decode=archive_reader("tar"))
        elif cid == "yes-head":
            programs = ["yes", "head"]
        elif cid == "echo-append":
            programs = ["bash"]
        for f in faults.split():
            fault = {"dev": F.DevFull, "full": lambda: F.DiskFull(0), "middle": lambda: F.DiskFull(SMALL)}[f]()
            cures = []
            if cid in ("openssl-dgst", "mlr-csv-cat", "xmllint-format", "xsltproc"):
                cures = [Cure("set -o pipefail; " + cmd.replace(" > {out}", " | cat > {out}"), PIPE_CURE)]
            out.append(Case("%s--%s" % (cid, fault.id), tool, "data" if tool not in ("tar", "cpio", "git") else "archives",
                            cmd, promise, url, fault, checker, setup, ver, out=name, cures=cures, programs=programs))
    return out


def setup_with_tree():
    def s(ctx):
        setup_src(ctx)
        ctx.expected = TREE_CANON
    return s


def setup_repo_expect():
    def s(ctx):
        setup_repo(ctx)
        ctx.expected = TREE_CANON
    return s


# ---------------------------------------------------------------- media, made and checked without the tested tool

def make_wav(seconds=3, rate=8000):
    buf = io.BytesIO()
    frames = b"".join(struct.pack("<h", int(8000 * ((i * 7) % 200 - 100) / 100)) for i in range(seconds * rate))
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
    return buf.getvalue(), frames


WAV, WAV_FRAMES = make_wav()


def wav_frames(b):
    with wave.open(io.BytesIO(b)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, 8000):
            raise ValueError("format changed")
        return w.readframes(w.getnframes())


def make_png(w=200, h=150):
    raw = b"".join(b"\0" + bytes(v for x in range(w) for v in ((x * 3 + y) % 256, (y * 5) % 256, (x + y * 2) % 256)) for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    pixels = b"".join(raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h))
    return png, pixels, w, h


PNG, PNG_PIXELS, PNG_W, PNG_H = make_png()


def ppm_pixels(b):
    """Read a binary PPM (P6): four header fields, one whitespace byte, then the pixels."""
    fields, i = [], 0
    while len(fields) < 4:
        while b[i:i + 1].isspace():
            i += 1
        if b[i:i + 1] == b"#":
            while b[i:i + 1] not in (b"\n", b""):
                i += 1
            continue
        j = i
        while j < len(b) and not b[j:j + 1].isspace():
            j += 1
        fields.append(b[i:j])
        i = j
    if fields != [b"P6", b"%d" % PNG_W, b"%d" % PNG_H, b"255"]:
        raise ValueError("unexpected header %r" % fields)
    return b[i + 1:]


def make_pdf(lines):
    """A small PDF with one line of text per row, several pages, built by hand."""
    objs = []
    pages = [lines[i:i + 40] for i in range(0, len(lines), 40)]
    kids = []
    # 1 catalog, 2 pages, 3 font, then page/content pairs
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(None)
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for page in pages:
        stream = b"BT /F1 11 Tf 50 780 Td 14 TL " + b"".join(b"(" + l + b") Tj T* " for l in page) + b"ET"
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
                    % (len(objs) + 2))
        kids.append(len(objs))
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objs[1] = b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % k for k in kids) + b"] /Count %d >>" % len(kids)
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


PDF_LINES = [b"Row %04d the quick brown fox" % i for i in range(400)]
PDF = make_pdf(PDF_LINES)


class AllRowsPresent:
    """Every row token of the input appears in the output text."""

    def __init__(self, tokens, label):
        self.tokens, self.label = tokens, label

    def __call__(self, ctx, run):
        path = ctx.path("out")
        if path == "/dev/full":
            return False, "%d bytes reached /dev/full (it accepts none)" % C.bytes_reached_dev_full(run["_trace"])
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars["out"]
        with open(path, "rb") as f:
            got = f.read()
        missing = [t for t in self.tokens if t not in got]
        if missing:
            return False, "%d of %d %s missing from the output, first: %r" % (len(missing), len(self.tokens), self.label, missing[0])
        return True, "all %d %s are in the output" % (len(self.tokens), self.label)

    def damage(self, ctx):
        C.OutputEquals().damage(ctx)


def media_cases():
    out = []
    specs = [
        ("ffmpeg-wav", "ffmpeg", "ffmpeg -nostdin -loglevel error -i in.wav {out}", {"in.wav": WAV}, WAV_FRAMES, wav_frames,
         "ffmpeg converts the input to the output file.", "https://ffmpeg.org/ffmpeg.html", "ffmpeg -version | head -1", "out.wav"),
        ("sox-wav", "sox", "sox in.wav {out}", {"in.wav": WAV}, WAV_FRAMES, wav_frames,
         "sox writes the converted audio file.", "https://linux.die.net/man/1/sox", "sox --version", "out.wav"),
        ("convert-png-ppm", "convert", "convert in.png {out}", {"in.png": PNG}, PNG_PIXELS, ppm_pixels,
         "convert writes the image in the new format.", "https://imagemagick.org/script/convert.php", "convert -version | head -1", "out.ppm"),
    ]
    for cid, tool, cmd, files, expected, decode, promise, url, ver, name in specs:
        # ffmpeg and sox choose the output format from the file name, so /dev/full is no test for them.
        faults = (F.DiskFull(SMALL),) if tool in ("ffmpeg", "sox") else (F.DevFull(), F.DiskFull(SMALL))
        for fault in faults:
            cures = [Cure("set -o pipefail; sox in.wav -t wav - | cat > {out}", PIPE_CURE + " (sox writes to standard output with -)")] if tool == "sox" else []
            out.append(Case("%s--%s" % (cid, fault.id), tool, "media", cmd, promise, url, fault,
                            C.OutputEquals(decode=decode), setup_with(files, expected), ver, out=name, cures=cures))
    tokens = [l.split(b" the")[0] for l in PDF_LINES]
    for fault in (F.DevFull(), F.DiskFull(0)):
        out.append(Case("pdftotext--%s" % fault.id, "pdftotext", "media", "pdftotext in.pdf {out}",
                        "pdftotext writes the text of the PDF to the output file.", "https://manpages.ubuntu.com/manpages/noble/man1/pdftotext.1.html",
                        fault, AllRowsPresent(tokens, "rows"), setup_with({"in.pdf": PDF}, None), "pdftotext -v 2>&1 | head -1", out="out.txt",
                        cures=[Cure("set -o pipefail; pdftotext in.pdf - | cat > {out}", PIPE_CURE + " (pdftotext writes to standard output with -)")]))
    md_tokens = [b"Paragraph %05d" % i for i in range(1500)]
    for fault in (F.DevFull(), F.DiskFull(SMALL)):
        out.append(Case("pandoc-html--%s" % fault.id, "pandoc", "media", "pandoc in.md -o {out}",
                        "pandoc writes the converted document to the output file.", "https://pandoc.org/MANUAL.html",
                        fault, AllRowsPresent(md_tokens, "paragraphs"), setup_with({"in.md": MD_TEXT}, None), "pandoc --version | head -1",
                        out="out.html"))
    return out


# ---------------------------------------------------------------- in-place edits on a small disk

class InPlaceDiskFull(F.DiskFull):
    """The file to edit lives on a small disk with less free space than the file needs."""

    def apply(self, ctx):
        super().apply(ctx)
        src = os.path.join(ctx.dir, ctx.inplace_name)
        dst = os.path.join(ctx.small_dir, ctx.inplace_name)
        with open(src, "rb") as f:
            data = f.read()
        # Give back room for most of the file but not a whole second copy.
        os.unlink(ctx.filler)
        with open(ctx.filler, "wb") as f:
            try:
                while True:
                    f.write(b"\0" * 65536)
                    f.flush()
            except OSError:
                pass
        size = os.path.getsize(ctx.filler)
        os.truncate(ctx.filler, max(0, size - len(data) - self.free))
        with open(dst, "wb") as f:
            f.write(data)
        os.unlink(src)
        ctx.vars["file"] = dst
        st = os.statvfs(F.SMALL_DISK)
        ctx.notes["free_bytes_before_run"] = st.f_bavail * st.f_frsize


class FileEquals(C.OutputEquals):
    def __init__(self):
        super().__init__(var="file")


def inplace_cases():
    out = []
    edited = TEXT.replace(b"fox", b"cat")
    def setup(ctx):
        write(os.path.join(ctx.dir, "data.txt"), TEXT)
        ctx.inplace_name = "data.txt"
        ctx.vars["file"] = "data.txt"
        ctx.expected = edited
    specs = [
        ("sed-i", "sed", "sed -i 's/fox/cat/' {file}", "sed -i edits the file in place.",
         "https://www.gnu.org/software/sed/manual/html_node/Command_002dLine-Options.html", "sed --version | head -1"),
        ("perl-pi", "perl", "perl -pi -e 's/fox/cat/' {file}", "perl -pi edits the file in place.",
         "https://perldoc.perl.org/perlrun#-i[extension]", "perl -e 'print $^V'"),
    ]
    for cid, tool, cmd, promise, url, ver in specs:
        out.append(Case("%s--disk-full-middle" % cid, tool, "data", cmd, promise, url, InPlaceDiskFull(4096),
                        FileEquals(), setup, ver, out="data.txt"))
        ro = F.ReadOnlyDir()
        cures = [Cure("perl -Mwarnings=FATAL,inplace -pi -e 's/fox/cat/' {file}", "make the inplace warning fatal: -Mwarnings=FATAL,inplace")] if tool == "perl" else []
        out.append(Case("%s--read-only-dir" % cid, tool, "data", cmd, promise, url, ReadOnlyFileDir(),
                        FileEquals(), setup, ver, out="data.txt", cures=cures))
    return out


class ReadOnlyFileDir(F.ReadOnlyDir):
    """The file to edit is writable, but its folder is not (so a temporary file cannot be made)."""

    def apply(self, ctx):
        d = os.path.join(ctx.dir, "ro")
        os.mkdir(d)
        os.rename(os.path.join(ctx.dir, ctx.inplace_name), os.path.join(d, ctx.inplace_name))
        ctx.vars["file"] = os.path.join(d, ctx.inplace_name)
        os.chmod(d, 0o555)
        ctx.notes["folder_mode"] = oct(os.stat(d).st_mode & 0o777)


# ---------------------------------------------------------------- file operations

def fileop_cases():
    out = []
    big = lines_text(2000, "big")

    def s_big(ctx):
        write(os.path.join(ctx.dir, "big.txt"), big)
        ctx.expected = big
        ctx.tree = {"big.txt": big}

    disk = lambda: DiskFullDir(16384)
    out.append(Case("mv-other-disk--disk-full-middle", "mv", "archives", "mv big.txt {outdir}/",
                    "mv moves the file to the folder (copying it when the folder is on another disk).",
                    COREUTILS + "mv-invocation.html", disk(), DirTreeEquals(), with_outdir(s_big), "mv --version | head -1"))
    out.append(Case("install-m--disk-full-middle", "install", "archives", "install -m 644 big.txt {outdir}/",
                    "install copies the file and sets its mode.", COREUTILS + "install-invocation.html",
                    disk(), DirTreeEquals(), with_outdir(s_big), "install --version | head -1"))
    out.append(Case("split--disk-full-middle", "split", "archives", "split -l 500 big.txt {outdir}/part-",
                    "split writes the pieces of the file.", COREUTILS + "split-invocation.html",
                    disk(), SplitEquals(), with_outdir(s_big), "split --version | head -1"))
    specs = [
        ("mkdir-p", "mkdir", "mkdir -p {outdir}/a/b/c", "mkdir -p makes the folder and any missing parents.",
         "mkdir-invocation.html", PathExists("a/b/c", dir=True), False),
        ("ln-s", "ln", "ln -s /etc/hostname {outdir}/link", "ln -s makes the link.", "ln-invocation.html",
         PathExists("link", link=True), False),
        ("touch", "touch", "touch {outdir}/new.txt", "touch makes the file if it does not exist.", "touch-invocation.html",
         PathExists("new.txt"), False),
        ("rm-rf", "rm", "rm -rf {outdir}/old", "rm -rf removes the folder and everything in it.", "rm-invocation.html",
         PathGone("old"), True),
    ]
    for cid, tool, cmd, promise, page, checker, prefill in specs:
        out.append(Case("%s--read-only-dir" % cid, tool, "archives", cmd, promise, COREUTILS + page,
                        ReadOnlyOutdir(), checker, s_ro(prefill), "%s --version | head -1" % tool))
    return out


def s_ro(prefill):
    """A folder named ro (writable in good runs; the fault takes away write permission)."""
    def s(ctx):
        d = os.path.join(ctx.dir, "ro")
        os.mkdir(d)
        if prefill:
            write(os.path.join(d, "old", "a.txt"), b"x")
            write(os.path.join(d, "old", "b", "c.txt"), b"y")
        ctx.vars["outdir"] = d
    return s


class ReadOnlyOutdir(F.ReadOnlyDir):
    def apply(self, ctx):
        d = ctx.vars["outdir"]
        old = os.path.join(d, "old")
        if os.path.isdir(old):
            os.chmod(os.path.join(old, "b"), 0o555)
            os.chmod(old, 0o555)
        os.chmod(d, 0o555)
        ctx.notes["folder_mode"] = oct(os.stat(d).st_mode & 0o777)

    def proof(self, ctx, run):
        # mkdir -p and rm -r move into the folder and use short names, so the path may not show "/ro".
        import re
        pat = re.compile(r"^\d+\s+(mkdir|mkdirat|openat|symlink|symlinkat|link|linkat|unlink|unlinkat|rename\w*)\(.*= -1 (EACCES|EPERM|EROFS)")
        lines = [l for l in run["_trace"].splitlines() if pat.match(l)]
        return bool(lines), ["folder mode: %s" % ctx.notes.get("folder_mode")] + lines[:3]

    def cleanup(self, ctx):
        for root, dirs, files in os.walk(ctx.dir):
            for x in dirs:
                try:
                    os.chmod(os.path.join(root, x), 0o755)
                except OSError:
                    pass


class _PathCheck:
    def base(self, ctx):
        return ctx.vars.get("outdir") or ctx.dir

    def damage(self, ctx):
        raise NotImplementedError


class PathExists(_PathCheck):
    def __init__(self, rel, dir=False, link=False):
        self.rel, self.dir, self.link = rel, dir, link

    def __call__(self, ctx, run):
        p = os.path.join(self.base(ctx), self.rel)
        ok = os.path.islink(p) if self.link else (os.path.isdir(p) if self.dir else os.path.isfile(p))
        return ok, "%s %s" % (self.rel, "is there" if ok else "is missing")

    def damage(self, ctx):
        p = os.path.join(self.base(ctx), self.rel)
        if self.dir:
            os.rmdir(p)
        else:
            os.unlink(p)


class PathGone(_PathCheck):
    def __init__(self, rel):
        self.rel = rel

    def __call__(self, ctx, run):
        p = os.path.join(self.base(ctx), self.rel)
        gone = not os.path.lexists(p)
        return gone, "%s %s" % (self.rel, "is gone" if gone else "is still there")

    def damage(self, ctx):
        write(os.path.join(self.base(ctx), self.rel, "a.txt"), b"x")


class SplitEquals:
    def __call__(self, ctx, run):
        base = ctx.vars.get("outdir") or ctx.dir
        names = sorted(n for n in os.listdir(base) if n.startswith("part-"))
        got = b""
        for n in names:
            with open(os.path.join(base, n), "rb") as f:
                got += f.read()
        want = ctx.expected
        ok = got == want and len(names) == 4
        return ok, "%d pieces, %d of %d bytes" % (len(names), len(got), len(want))

    def damage(self, ctx):
        base = ctx.vars.get("outdir") or ctx.dir
        names = sorted(n for n in os.listdir(base) if n.startswith("part-"))
        os.unlink(os.path.join(base, names[-1]))


ALL_PARTS = [data_cases, media_cases, inplace_cases, fileop_cases]


def all_cases():
    out = []
    for f in ALL_PARTS:
        out.extend(f())
    return out
