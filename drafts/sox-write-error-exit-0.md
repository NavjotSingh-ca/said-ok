# Draft report for SoX

Where it would go: https://sourceforge.net/p/sox/bugs/ (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** SoX v14.4.2 (Ubuntu 24.04)

**Steps:**

```
sox in.wav /path/on/a/full/disk/out.wav; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints `sox FAIL sox: ... error writing output file: No space left on device`, then exits 0.

**What the documentation says:** The man page's Exit Status section says SoX exits 2 "if an error occurs during audio processing".

**Expected:** Exit 2.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
