# Draft report for BusyBox

Where it would go: the BusyBox bug tracker or mailing list (https://busybox.net/), not sent

**Title:** Many applets exit 0 when standard output cannot be written

**Version:** BusyBox v1.37.0 (Alpine 3.21)

**Steps:**

```
seq 1 20000 > d.txt
wc -w < d.txt > /dev/full; echo $?
grep -n 1 d.txt > /dev/full; echo $?
md5sum d.txt > /dev/full; echo $?
hexdump -C d.txt > /dev/full; echo $?
uname -a > /dev/full; echo $?
cat d.txt > /dev/full; echo $?
```

(`/dev/full` is a special file on Linux where every write fails with "No space left on device". A small full disk gives the same result.)

**What happens:** Every command above except `cat` prints nothing and exits 0. `cat` prints "write error: No space left on device" and exits 1.

In our tests the same happened for awk, comm, factor, grep -l, id, ls, ls -R, md5sum, sha1sum, sha256sum, sha512sum, uname, wc -l and wc -w, on /dev/full and on a small disk that fills up.

**What the documentation says:** The BusyBox command help (https://busybox.net/downloads/BusyBox.html) does not describe the exit status when output cannot be written. The GNU versions of these programs end with an error in the same test.

**Expected:** A message and a non-zero exit, as `cat` already does.

**Why it matters:** scripts and automated tools check the exit code to decide whether the job worked. With 0 they carry on with a missing or cut-off file. BusyBox is the default userland on Alpine, which many container images use.

We found this with Said OK, which tests commands under deliberate faults: https://github.com/NavjotSingh-ca/said-ok. The raw records are in that repository. We have not checked whether the newest release still does this.

Found by a person and an AI working together.
