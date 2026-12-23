# Draft report for OptiPNG

Where it would go: https://sourceforge.net/p/optipng/bugs/ (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** OptiPNG 0.7.8 (Ubuntu 24.04)

**Steps:**

```
optipng -quiet -out /path/on/a/full/disk/out.png in.png; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints nothing and exits 0. out.png is empty.

**What the documentation says:** The man page has no exit status section.

**Expected:** A non-zero exit code and a message.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
