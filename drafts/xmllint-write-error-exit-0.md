# Draft report for libxml2 (xmllint)

Where it would go: https://gitlab.gnome.org/GNOME/libxml2/-/issues (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** xmllint 2.9.14 (libxml 20914, Ubuntu 24.04)

**Steps:**

```
xmllint --format big.xml > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints `I/O error : No space left on device` and `I/O error : write error`, then exits 0.

**What the documentation says:** The man page's DIAGNOSTICS section lists return code 6, "Error writing output" (https://gnome.pages.gitlab.gnome.org/libxml2/xmllint.html).

**Expected:** Exit 6.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
