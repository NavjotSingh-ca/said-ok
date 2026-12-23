"""The faults: what is broken on purpose, and how we prove it happened.

Each fault has:
  apply(ctx)            break the world for a fault run (good runs skip this)
  proof(ctx, run)       -> (True/False, evidence lines)
  cleanup(ctx)          undo anything outside the run folder
"""

import os
import re

from core import pids_exits, pid_programs, remove_run_dir

import os as _os
# A small disk: a 1 MiB tmpfs mounted by the host script, or on macOS a RAM disk (SAIDOK_SMALL).
SMALL_DISK = _os.environ.get("SAIDOK_SMALL", "/small")
# On macOS there is no strace: only faults whose proof needs no trace can be tested.
NO_TRACE = _os.environ.get("SAIDOK_NO_STRACE") == "1"


class Fault:
    id = "none"
    description = ""
    timing = False      # True: 30 repeats (METHOD.md rule 5)
    needs_trace = True  # False: the proof also works with no strace (macOS)

    def apply(self, ctx):
        pass

    def proof(self, ctx, run):
        return False, ["no proof defined"]

    def cleanup(self, ctx):
        pass

    def describe(self):
        return {"id": self.id, "description": self.description}


def _failed_calls(trace, path_part, errno):
    """Lines where a call on a file whose path contains `path_part` failed with errno."""
    pat = re.compile(r"^\d+\s+\w+\(\d+<[^>]*" + re.escape(path_part) + r"[^>]*>.*= -1 " + errno + r"\b", re.M)
    lines = pat.findall(trace)
    if not lines:
        pat2 = re.compile(r'^\d+\s+\w+\(.*"[^"]*' + re.escape(path_part) + r'[^"]*".*= -1 ' + errno + r"\b", re.M)
        lines = pat2.findall(trace)
    return [m if isinstance(m, str) else m[0] for m in lines]


def _lines(trace, regex):
    return [m.group(0) for m in re.finditer(regex, trace, re.M)]


def targets(ctx):
    """The server plans a network fault hits: the ones marked as the target, or all."""
    marked = [p for p in ctx.plans if getattr(p, "target", False)]
    return marked or ctx.plans



def fill_disk(filler):
    """Write zeros to `filler` until the disk it is on is full."""
    # Unbuffered, so no half-written buffer is flushed again (and fails) when the file is closed.
    # On macOS a write that fills the disk can leave such a buffer behind.
    fd = os.open(filler, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        while True:
            try:
                if os.write(fd, b"\0" * 65536) == 0:
                    break
            except OSError:
                try:
                    os.write(fd, b"\0" * 512)      # fill the last part smaller than one chunk
                except OSError:
                    break
    finally:
        os.close(fd)

class DevFull(Fault):
    id = "dev-full"
    description = "The output goes to /dev/full, where every write fails with 'no space left on device'."

    def apply(self, ctx):
        ctx.vars["out"] = "/dev/full"

    def proof(self, ctx, run):
        lines = _lines(run["_trace"], r"^\d+\s+(write|writev|pwrite64|pwritev2?|sendfile|splice|copy_file_range)\(\d+</dev/full>.*= -1 ENOSPC.*$")
        return bool(lines), lines[:3]


class DiskFull(Fault):
    needs_trace = False
    """The output goes to a small disk that is full (free=0) or nearly full."""

    def __init__(self, free=0):
        self.free = free
        self.id = "disk-full" if free == 0 else "disk-full-middle"
        self.description = ("The output goes to a small disk that is already full."
                            if free == 0 else
                            "The output goes to a small disk with only %d KiB free, so it fills up in the middle." % (free // 1024))

    def apply(self, ctx):
        if NO_TRACE:
            # One small disk serves every case here (no container per case), so check that it is empty.
            st = os.statvfs(SMALL_DISK)
            free, total = st.f_bavail * st.f_frsize, st.f_blocks * st.f_frsize
            if free < total // 2:
                raise RuntimeError("the small disk is not empty before the run: %d of %d bytes free; it holds %s"
                                   % (free, total, sorted(os.listdir(SMALL_DISK))[:20]))
        base = os.path.join(SMALL_DISK, ctx.token)
        os.mkdir(base)
        ctx.small_dir = base
        ctx.vars["out"] = os.path.join(base, os.path.basename(ctx.vars["out"]))
        ctx.vars["outdir"] = base
        # fill the disk, then give back exactly `free` bytes
        filler = os.path.join(SMALL_DISK, ctx.token + ".fill")
        ctx.filler = filler
        fill_disk(filler)
        if self.free:
            size = os.path.getsize(filler)
            os.truncate(filler, max(0, size - self.free))
        st = os.statvfs(SMALL_DISK)
        ctx.notes["free_bytes_before_run"] = st.f_bavail * st.f_frsize

    def proof(self, ctx, run):
        where = re.escape(SMALL_DISK + "/" + ctx.token)
        lines = _lines(run["_trace"], r"^\d+\s+\w+\(.*" + where + r".*= -1 ENOSPC.*$")
        st = os.statvfs(SMALL_DISK)
        free_after = st.f_bavail * st.f_frsize
        ev = ["free bytes before run: %s, after: %d" % (ctx.notes.get("free_bytes_before_run"), free_after)]
        if lines:
            return True, ev + lines[:3]
        if NO_TRACE:
            # No trace: the proof is that the disk had little room before the run and none after.
            before = ctx.notes.get("free_bytes_before_run") or 0
            ok = before <= max(self.free, 4096) + 65536 and free_after < 65536
            return ok, ev + ["no trace on this system; the disk was nearly full before the run and full after it"]
        # Some programs stop after a short write (the kernel wrote fewer bytes than asked,
        # because the disk ran out) and never make the call that would return ENOSPC.
        # Then the proof is: the disk is full after the run, and the program wrote there.
        wrote = _lines(run["_trace"], r"^\d+\s+(write|pwrite64|writev)\(\d+<" + where + r"[^>]*>.*= \d+.*$")
        if free_after < 4096 and wrote:
            return True, ev + ["no ENOSPC call; the disk was full after the run"] + wrote[-1:]
        return False, ev

    def cleanup(self, ctx):
        if getattr(ctx, "filler", None) and os.path.exists(ctx.filler):
            os.unlink(ctx.filler)
        if getattr(ctx, "small_dir", None) and os.path.isdir(ctx.small_dir):
            remove_run_dir(ctx.small_dir, SMALL_DISK)


class HttpStatus(Fault):
    needs_trace = False
    def __init__(self, status=404):
        self.status = status
        self.id = "http-%d" % status
        self.description = "Our local server answers %d with a short HTML error page." % status

    def apply(self, ctx):
        for plan in targets(ctx):
            plan.mode = "status"
            plan.status = self.status

    def proof(self, ctx, run):
        ev = [e for p in ctx.plans for e in p.log if e.get("event") == "sent-status"]
        return bool(ev), [str(e) for e in ev[:3]]


class HttpCut(Fault):
    needs_trace = False
    id = "http-cut"
    description = ("Our local server states the full length, sends half of the file, "
                   "then closes the connection.")
    timing = True

    def apply(self, ctx):
        for plan in targets(ctx):
            plan.mode = "cut"
            plan.cut_after = len(plan.body) // 2

    def proof(self, ctx, run):
        ev = [e for p in ctx.plans for e in p.log if e.get("event") == "cut"]
        return bool(ev), [str(e) for e in ev[:3]]


class StepFails(Fault):
    needs_trace = False
    """One step in a pipe, loop or find -exec fails.

    `arrange(ctx)` sets up the cause (for example: leave the input out).
    Proof: a process running `program` ended with a non-zero code, and the
    trace shows `evidence` (a regex) when one is given.
    """
    id = "step-fails"

    def __init__(self, program, cause, arrange, evidence=None):
        self.program = program
        self.cause = cause
        self.arrange = arrange
        self.evidence = evidence
        self.description = "One step (%s) fails: %s." % (program, cause)

    def apply(self, ctx):
        ctx.fault_on = True
        self.arrange(ctx)
        ctx.notes["arranged"] = self.cause

    def proof(self, ctx, run):
        if NO_TRACE:
            # No trace: the proof is that the cause was arranged before the run.
            return "arranged" in ctx.notes, ["no trace on this system; arranged before the run: %s" % ctx.notes.get("arranged")]
        trace = run["_trace"]
        progs = pid_programs(trace)
        exits = pids_exits(trace)
        failed = ["pid %s (%s) exited with %d" % (pid, progs[pid], code)
                  for pid, code in exits.items()
                  if progs.get(pid) == self.program and code != 0]
        ev = _lines(trace, self.evidence) if self.evidence else []
        # With a failed call to show, that call is the proof. Without one
        # (for example "target already exists"), the step's non-zero exit is.
        ok = bool(ev) if self.evidence else bool(failed)
        return ok, failed[:3] + ev[:3]


class Inject(Fault):
    """Fail one system call with strace --inject (used in the sweep)."""

    def __init__(self, syscall, errno, when):
        self.syscall, self.errno, self.when = syscall, errno, when
        self.id = "inject-%s-%s-%s" % (syscall, errno, when)
        self.description = "The %s call number %s fails with %s." % (syscall, when, errno)

    def apply(self, ctx):
        ctx.inject = "%s:error=%s:when=%s" % (self.syscall, self.errno, self.when)

    def proof(self, ctx, run):
        lines = _lines(run["_trace"], r"^.*\(INJECTED\)$")
        return bool(lines), lines[:3]


class ReadOnlyDir(Fault):
    """The output folder exists, but the user may not write in it."""
    id = "read-only-dir"
    description = "The output folder exists but is read-only for this user."

    def apply(self, ctx):
        d = os.path.join(ctx.dir, "ro")
        os.mkdir(d)
        ctx.vars["out"] = os.path.join(d, os.path.basename(ctx.vars["out"]))
        ctx.vars["outdir"] = d
        os.chmod(d, 0o555)
        ctx.notes["folder_mode"] = oct(os.stat(d).st_mode & 0o777)

    def proof(self, ctx, run):
        lines = _lines(run["_trace"], r"^\d+\s+\w+\(.*/ro\b.*= -1 (EACCES|EPERM|EROFS).*$")
        return bool(lines), ["folder mode: %s" % ctx.notes.get("folder_mode")] + lines[:3]


class InputDamaged(Fault):
    """The input file is cut in half, or has one byte changed in the middle."""

    def __init__(self, name, how="cut"):
        self.name, self.how = name, how
        self.id = "input-cut" if how == "cut" else "input-byte-changed"
        self.description = ("The input file %s is cut off in the middle." % name if how == "cut"
                            else "One byte in the middle of the input file %s is changed." % name)

    def apply(self, ctx):
        p = os.path.join(ctx.dir, self.name)
        with open(p, "rb") as f:
            data = f.read()
        if self.how == "cut":
            new = data[: len(data) // 2]
        else:
            i = len(data) // 2
            new = data[:i] + bytes([data[i] ^ 0x55]) + data[i + 1:]
        with open(p, "wb") as f:
            f.write(new)
        import hashlib
        ctx.notes["input"] = {"name": self.name, "size_before": len(data), "size_after": len(new),
                              "sha256_before": hashlib.sha256(data).hexdigest()[:16],
                              "sha256_after": hashlib.sha256(new).hexdigest()[:16]}

    def proof(self, ctx, run):
        n = ctx.notes.get("input", {})
        changed = n and n["sha256_before"] != n["sha256_after"]
        opened = _lines(run["_trace"], r'^\d+\s+\w+\(.*' + re.escape(self.name) + r'.*= \d+.*$')
        return bool(changed and opened), ["input changed: %s" % n] + opened[:2]


class Arranged(Fault):
    """A fault that is put in place by the case itself (a bad SQL line, misnamed tests).

    Proof: `verify(ctx)` checks, just before the run, that the fault is in
    place, and the trace shows the tested program opened the file.
    """

    def __init__(self, id, description, arrange, verify, opened=None):
        self.id, self.description = id, description
        self.arrange, self.verify, self.opened = arrange, verify, opened

    def apply(self, ctx):
        self.arrange(ctx)
        ctx.notes["arranged"] = self.verify(ctx)

    def proof(self, ctx, run):
        ok, what = ctx.notes.get("arranged", (False, "not checked"))
        ev = ["arranged: %s" % what]
        if self.opened:
            lines = _lines(run["_trace"], r'^\d+\s+\w+\(.*' + re.escape(self.opened) + r'.*= \d+.*$')
            ev += lines[:2]
            ok = ok and bool(lines)
        return ok, ev
