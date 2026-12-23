# Draft report for libxslt (xsltproc)

Where it would go: https://gitlab.gnome.org/GNOME/libxslt/-/issues (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** xsltproc with libxml 20914, libxslt 10139 (Ubuntu 24.04)

**Steps:**

```
xsltproc style.xsl data.xml > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints `I/O error : write error`, then exits 0.

**What the documentation says:** The man page's DIAGNOSTICS section lists code 11, "Could not write the result to the output file" (https://gnome.pages.gitlab.gnome.org/libxslt/xsltproc.html).

**Expected:** Exit 11.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
