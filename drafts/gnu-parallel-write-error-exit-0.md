# Draft report for GNU parallel

Where it would go: the bug-parallel mailing list (https://lists.gnu.org/mailman/listinfo/bug-parallel), not sent

**Title:** parallel exits 0 when it cannot write the jobs' output

**Version:** GNU parallel 20231122 (Ubuntu 24.04); the same on Debian 12 and Alpine 3.21

**Steps:**

```
seq 1 20000 | parallel --will-cite -k -N 1000 echo > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full disk gives the same result.)

**What happens:** Every job runs, but none of their output can be written. parallel prints nothing and exits 0.

**What the documentation says:** The Exit status section says 0 means "All jobs ran without error" and 255 means "Other error" (https://www.gnu.org/software/parallel/man.html). It does not say what happens when parallel itself cannot write.

**Expected:** A message and exit 255 ("Other error").

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
