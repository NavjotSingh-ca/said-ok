# Draft report for TypeScript

Where it would go: https://github.com/microsoft/TypeScript/issues (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** tsc 5.7.2 (npm), Node.js on Ubuntu 24.04

**Steps:**

```
tsc --outDir /path/on/a/nearly/full/disk src/index.ts; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints nothing and exits 0. The emitted .js file is cut short.

**What the documentation says:** We found no documentation of exit codes or of output write failures.

**Expected:** A diagnostic (for example TS5033, "Could not write file") and a non-zero exit code.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
