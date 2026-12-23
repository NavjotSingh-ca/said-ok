# Draft report for Miller

Where it would go: https://github.com/johnkerl/miller/issues (not sent)

**Title:** Exit status 0 when the output cannot be written

**Version:** mlr 6.11.0 (Ubuntu 24.04)

**Steps:**

```
seq 1 50000 | mlr --inidx cat > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full tmpfs gives the same result.)

**What happens:** It prints nothing and exits 0.

**What the documentation says:** The manual says the exit code is "1 if an error was encountered. There should be helpful text written to stderr" (https://miller.readthedocs.io/en/6.21.0/reference-main-overview/).

**Expected:** Exit 1 and a message.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records, with the trace of each run, are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
