"""Stage 10 cases from the plan's media family that were missing: LibreOffice without a
screen, Tesseract, and yq from the data family.
"""

import os
import subprocess

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, write
from cases_more import with_outdir
from cases_six import ReadOnlyOutdir, setup_with
from cases_six import SMALL
from cases_six_e import JSONB, reference

DOC_LINES = b"".join(b"Line %04d of the report: the quick brown fox jumps over the lazy dog.\n" % i for i in range(1500))
LO = "https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html"
TESS = "https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html"
YQ = "https://kislyuk.github.io/yq/"


def whole_pdf(b):
    ok = b.startswith(b"%PDF-") and b"%%EOF" in b[-1024:] and b.count(b"/Type /Page") + b.count(b"/Type/Page") >= 2
    return b"a whole PDF" if ok else b"not a whole PDF (%d bytes)" % len(b)


class ReadOnlyOutFolder(ReadOnlyOutdir):
    """The output folder is read-only; the proof must be a refused call on that folder itself."""

    def proof(self, ctx, run):
        import re
        d = re.escape(ctx.vars["outdir"])
        lines = [l for l in run["_trace"].splitlines()
                 if re.search(d, l) and re.search(r"= -1 (EACCES|EPERM|EROFS)", l)]
        return bool(lines), ["folder mode: %s" % ctx.notes.get("folder_mode")] + lines[:3]


PDF_CHECK = " && tail -c 1024 {outdir}/doc.pdf | grep -q '%%EOF'"


def lo_setup(ctx):
    write(os.path.join(ctx.dir, "doc.txt"), DOC_LINES)
    ctx.expected = b"a whole PDF"


def tess_setup(ctx):
    # The page to read is drawn here with Ghostscript's own built-in fonts (no font package
    # needed), not with the tested program.
    ps = os.path.join(ctx.dir, "page.ps")
    write(ps, b"""%!PS
<< /PageSize [1400 500] >> setpagedevice
1 setgray 0 0 1400 500 rectfill 0 setgray
/Helvetica findfont 40 scalefont setfont
40 420 moveto (Said OK tests commands under faults.) show
40 320 moveto (The quick brown fox jumps over the lazy dog.) show
40 220 moveto (Every run is repeated five times.) show
showpage
""")
    r = subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pnggray", "-r72",
                        "-o", os.path.join(ctx.dir, "scan.png"), ps], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("gs could not draw the page: " + r.stderr[-500:])


def all_cases():
    out = []
    lo_cmd = "soffice --headless -env:UserInstallation=file://$PWD/profile --convert-to pdf --outdir {outdir} doc.txt"
    lo_label = "soffice --headless --convert-to pdf --outdir out doc.txt"
    for fault in (F.DiskFull(SMALL), F.DiskFull(0)):
        out.append(Case("soffice-convert-pdf--%s" % fault.id, "soffice", "media", lo_cmd,
                        "soffice --convert-to writes the converted document into the output folder.", LO,
                        fault, C.OutputEquals(decode=whole_pdf), with_outdir(lo_setup), "soffice --version",
                        out="dest/doc.pdf", label=lo_label, programs=["soffice"],
                        cures=[Cure(lo_cmd + PDF_CHECK, "check that the PDF is there and ends with %%EOF")]))
    out.append(Case("soffice-convert-pdf--read-only-dir", "soffice", "media", lo_cmd,
                    "soffice --convert-to writes the converted document into the output folder.", LO,
                    ReadOnlyOutFolder(), C.OutputEquals(decode=whole_pdf), with_outdir(lo_setup), "soffice --version",
                    out="dest/doc.pdf", label=lo_label, programs=["soffice"],
                    cures=[Cure(lo_cmd + PDF_CHECK, "check that the PDF is there and ends with %%EOF")]))

    tess_ref = reference(tess_setup, "tesseract scan.png stdout > {out} 2>/dev/null")
    out.append(Case("tesseract-stdout--dev-full", "tesseract", "media", "tesseract scan.png stdout > {out}",
                    "tesseract writes the text it reads to standard output.", TESS,
                    F.DevFull(), C.OutputEquals(), tess_ref, "tesseract --version 2>&1 | head -1", out="out.txt",
                    cures=[Cure("set -o pipefail; tesseract scan.png stdout | cat > {out}",
                                "set -o pipefail, and pipe through cat, which reports write errors")]))

    out.append(Case("tesseract-file--disk-full", "tesseract", "media", "tesseract scan.png {outdir}/page",
                    "tesseract writes the text it reads to page.txt.", TESS,
                    F.DiskFull(0), C.OutputEquals(), with_outdir(tess_ref), "tesseract --version 2>&1 | head -1",
                    out="dest/page.txt", label="tesseract scan.png page",
                    cures=[Cure("tesseract scan.png {outdir}/page && [ -s {outdir}/page.txt ]",
                                "check that page.txt is there and not empty")]))

    names = b"".join(b"item %d\n" % i for i in range(3000))
    for fault in (F.DevFull(), F.DiskFull(SMALL)):
        out.append(Case("yq-r--%s" % fault.id, "yq", "data", "yq -r '.items[].name' data.yaml > {out}",
                        "yq -r writes the chosen strings, one per line.", YQ,
                        fault, C.OutputEquals(), setup_with({"data.yaml": JSONB}, names), "yq --version", out="out.txt",
                        cures=[Cure("set -o pipefail; yq -r '.items[].name' data.yaml | cat > {out}",
                                    "set -o pipefail, and pipe through cat, which reports write errors")]))
    for c in out:
        c.time_limit = 180
    return out
