# Draft report for GNU Binutils (strings)

Where it would go: https://sourceware.org/bugzilla/ (product binutils), not sent

**Title:** strings exits 0 when its output cannot be written

**Version:** GNU strings (GNU Binutils for Ubuntu) 2.42 (Ubuntu 24.04); the same on Debian 12 and Alpine 3.21

**Steps:**

```
head -c 200000 /dev/urandom | base64 > d.txt
strings -n 6 d.txt > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full disk gives the same result.)

**What happens:** It prints nothing and exits 0. On a nearly full disk, only the first part of the output reaches the file.

**What the documentation says:** The manual page for strings does not describe its exit status (https://sourceware.org/binutils/docs/binutils/strings.html).

**Expected:** A message and a non-zero exit, as GNU coreutils programs do.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
