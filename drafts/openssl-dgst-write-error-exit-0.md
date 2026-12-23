# Draft report for OpenSSL

Where it would go: https://github.com/openssl/openssl/issues (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** OpenSSL 3.0.13 (Ubuntu 24.04)

**Steps:**

```
openssl dgst -sha256 -r file > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints nothing and exits 0.

**What the documentation says:** The openssl-dgst manual does not describe write errors or the exit status.

**Expected:** A non-zero exit code and a message, as for other I/O errors.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
