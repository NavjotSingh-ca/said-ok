"""Said OK breaker: the parts that every case shares.

This file runs inside the throwaway test container, as an ordinary user.
It uses only the Python standard library.

Rules from METHOD.md enforced here:
  1 good runs first, 2 checker can say no, 3 proof of the fault,
  4 exit code read two ways, 5 repeats, 6 versions, 8 not root, 10 raw records.
"""

import base64
import gzip as _gzip
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time

TIME_LIMIT = 60
STRACE_CALLS = ",".join([
    "write", "pwrite64", "writev", "pwritev", "pwritev2", "copy_file_range",
    "sendfile", "splice", "fsync", "fdatasync", "close", "open", "openat",
    "creat", "rename", "renameat", "renameat2", "unlink", "unlinkat",
    "mkdir", "mkdirat", "symlink", "symlinkat", "link", "linkat", "execve", "connect", "exit_group", "ftruncate",
    "stat", "lstat", "newfstatat", "statx", "access", "faccessat", "faccessat2",
])
MESSAGE_WORDS = re.compile(
    r"error|fail|warn|cannot|can't|unable|denied|refused|no space|not found|"
    r"broken|abort|invalid", re.I)
KEEP_OUTPUT = 4096


class BrokenCase(Exception):
    """A rule of the method failed. Nothing may be published for this case."""


# ---------------------------------------------------------------- running

def run_traced(command, cwd, env=None, inject=None, time_limit=TIME_LIMIT,
               shell="bash", extra_calls=None):
    """Run `command` through `shell -c` under strace. Return a dict.

    The exit code is read from the process, and again from strace's log.
    """
    # The log lives next to the run folder, never inside it, so the command cannot see it.
    log = cwd.rstrip("/") + ".strace.log"
    calls = STRACE_CALLS + ("," + ",".join(extra_calls) if extra_calls else "")
    argv = ["strace", "-f", "-y", "-s", "64", "-o", log, "-e", "trace=" + calls]
    if inject:
        argv += ["-e", "inject=" + inject]
    argv += shell.split() + ["-c", command]
    full_env = dict(os.environ)
    full_env.update(env or {})
    started = time.time()
    proc = subprocess.Popen(argv, cwd=cwd, env=full_env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    timed_out = False
    try:
        out, err = proc.communicate(timeout=time_limit)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(proc.pid, signal.SIGKILL)
        out, err = proc.communicate()
    duration = round(time.time() - started, 3)
    rc = proc.returncode
    exit_code = 128 - rc if rc < 0 else rc
    try:
        with open(log, "r", errors="replace") as f:
            trace = f.read()
    except FileNotFoundError:
        trace = ""
    if os.path.exists(log):
        os.unlink(log)
    return {
        "command": command,
        "shell": shell,
        "inject": inject,
        "exit_code": exit_code,
        "signal": signal.Signals(-rc).name if rc < 0 else None,
        "strace_exit": strace_main_exit(trace),
        "timed_out": timed_out,
        "duration_s": duration,
        "stdout": out[:KEEP_OUTPUT].decode("utf-8", "replace"),
        "stderr": err[:KEEP_OUTPUT].decode("utf-8", "replace"),
        "stdout_bytes": len(out),
        "stderr_bytes": len(err),
        "_trace": join_resumed(trace),
        "_trace_raw": trace,
    }


def join_resumed(trace):
    """Put calls that strace split over two lines back on one line.

    With -f, strace writes "<unfinished ...>" when another process interrupts a
    call, and "<... name resumed>" when it ends. Proof patterns need whole calls.
    """
    pending = {}
    out = []
    for line in trace.splitlines():
        m = re.match(r"^(\d+)\s+(.*) <unfinished \.\.\.>$", line)
        if m:
            pending[m.group(1)] = m.group(2)
            continue
        m = re.match(r"^(\d+)\s+<\.\.\. \w+ resumed>(.*)$", line)
        if m and m.group(1) in pending:
            out.append("%s  %s%s" % (m.group(1), pending.pop(m.group(1)), m.group(2)))
            continue
        out.append(line)
    for pid, rest in pending.items():
        out.append("%s  %s <unfinished ...>" % (pid, rest))
    return "\n".join(out)


def run_untraced(command, cwd, env=None, time_limit=TIME_LIMIT, shell="bash"):
    """For commands that cannot run under strace (sudo: a traced program loses its setuid rights).

    The exit code is still read two ways: from the process, and by a separate
    shell that starts the command and writes down the status it saw.
    """
    side = cwd.rstrip("/") + ".exit"
    wrapper = '%s -c "$1"; s=$?; echo $s > "$2"; exit $s' % shell
    full_env = dict(os.environ)
    full_env.update(env or {})
    started = time.time()
    proc = subprocess.Popen(["sh", "-c", wrapper, "wrapper", command, side], cwd=cwd, env=full_env,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    timed_out = False
    try:
        out, err = proc.communicate(timeout=time_limit)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(proc.pid, signal.SIGKILL)
        out, err = proc.communicate()
    seen = None
    if os.path.exists(side):
        try:
            seen = int(open(side).read().strip())
        except ValueError:
            seen = None
        os.unlink(side)
    rc = proc.returncode
    exit_code = 128 - rc if rc < 0 else rc
    return {
        "command": command, "shell": shell, "inject": None, "traced": False,
        "exit_code": exit_code, "signal": signal.Signals(-rc).name if rc < 0 else None,
        "strace_exit": seen, "timed_out": timed_out, "duration_s": round(time.time() - started, 3),
        "stdout": out[:KEEP_OUTPUT].decode("utf-8", "replace"), "stderr": err[:KEEP_OUTPUT].decode("utf-8", "replace"),
        "stdout_bytes": len(out), "stderr_bytes": len(err), "_trace": "", "_trace_raw": "",
    }


EXIT_LINE = re.compile(r"^(\d+)\s+\+\+\+ (exited with (\d+)|killed by (SIG\w+)[^+]*) \+\+\+$", re.M)


def strace_main_exit(trace):
    """How the first (main) process ended, according to strace's own log."""
    first = re.match(r"^(\d+)\s", trace)
    if not first:
        return None
    main_pid = first.group(1)
    for m in EXIT_LINE.finditer(trace):
        if m.group(1) == main_pid:
            if m.group(3) is not None:
                return int(m.group(3))
            return 128 + int(signal.Signals[m.group(4)])
    return None


def pids_exits(trace):
    """Map pid -> exit code for every process strace saw end."""
    result = {}
    for m in EXIT_LINE.finditer(trace):
        if m.group(3) is not None:
            result[m.group(1)] = int(m.group(3))
        else:
            result[m.group(1)] = 128 + int(signal.Signals[m.group(4)])
    return result


def pid_programs(trace):
    """Map pid -> last program it executed successfully."""
    result = {}
    for line in join_resumed(trace).splitlines():
        m = re.match(r'^(\d+)\s+execve\("([^"]+)".*\)\s+= 0$', line)
        if m:
            result[m.group(1)] = os.path.basename(m.group(2))
    return result


def printed_message(run):
    if run["stderr_bytes"] > 0:
        return True
    return bool(MESSAGE_WORDS.search(run["stdout"]))


# ---------------------------------------------------------------- verdicts

VERDICTS = ["Honest", "Silent lie", "Quiet lie", "False alarm", "Survived",
            "Hung", "Not a test"]


def decide(timed_out, fault_proven, exit_agrees, done, exit_code, printed):
    """The verdict rule of METHOD.md, in its fixed order."""
    if timed_out:
        return "Hung"
    if not fault_proven or done is None or not exit_agrees:
        return "Not a test"
    if done:
        return "Survived" if exit_code == 0 else "False alarm"
    if exit_code != 0:
        return "Honest"
    return "Quiet lie" if printed else "Silent lie"


# ---------------------------------------------------------------- recorder test

def recorder_selftest(workroot):
    """Rule 4: the exit code recorder must read 0, 1, 2, 134 and 137 right."""
    cases = [("exit 0", 0), ("exit 1", 1), ("exit 2", 2),
             ("python3 -c 'import os; os.abort()'", 134),
             ("kill -9 $$", 137)]
    results = []
    runners = (run_untraced,) if os.environ.get("SAIDOK_NO_STRACE") == "1" else (run_traced, run_untraced)
    for runner in runners:
        for command, expected in cases:
            d = tempfile.mkdtemp(prefix="recorder-", dir=workroot)
            r = runner(command, d, time_limit=20)
            ok = r["exit_code"] == expected and r["strace_exit"] == expected
            results.append({"command": command, "expected": expected, "runner": runner.__name__,
                            "exit_code": r["exit_code"], "strace_exit": r["strace_exit"],
                            "ok": ok})
            remove_run_dir(d, workroot)
    if not all(x["ok"] for x in results):
        raise BrokenCase("exit code recorder read a known code wrong: %r" % results)
    return results


# ---------------------------------------------------------------- folders

def remove_run_dir(path, root):
    """Delete one run folder. Never with a wildcard, never an empty path."""
    if not path or not root:
        raise RuntimeError("refusing to delete: empty path")
    path = os.path.realpath(path)
    root = os.path.realpath(root)
    if not path or not root or len(root) < 5 or not path.startswith(root + os.sep):
        raise RuntimeError("refusing to delete %r outside %r" % (path, root))
    # make everything writable first (tests may chmod files)
    for dirpath, dirnames, filenames in os.walk(path):
        for name in dirnames:
            p = os.path.join(dirpath, name)
            if not os.path.islink(p):
                os.chmod(p, 0o700)
    shutil.rmtree(path)


def pack_trace(trace):
    """Keep a strace log in the raw record, compressed."""
    return base64.b64encode(_gzip.compress(trace.encode("utf-8", "replace"))).decode()


# ---------------------------------------------------------------- versions

def sh(cmd):
    try:
        return subprocess.run(["bash", "-c", cmd], capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception as e:  # recorded, never hidden
        return "unavailable: %s" % e


def environment():
    osr = {}
    try:
        for line in open("/etc/os-release"):
            k, _, v = line.strip().partition("=")
            osr[k] = v.strip('"')
    except OSError:
        pass
    if not osr and sh("uname -s") == "Darwin":
        osr = {"PRETTY_NAME": "macOS " + sh("sw_vers -productVersion"), "ID": "macos"}
    return {
        "os": osr.get("PRETTY_NAME", "unknown"),
        "os_id": osr.get("ID", "unknown"),
        "kernel": sh("uname -sr"),
        "arch": sh("uname -m"),
        "bash": sh("bash --version | head -1"),
        "strace": "none (not used on this system)" if os.environ.get("SAIDOK_NO_STRACE") == "1" else sh("strace -V | head -1"),
        "python": sh("python3 --version"),
        "busybox": sh("command -v busybox >/dev/null && busybox 2>&1 | head -1 || echo none"),
        "uid": os.getuid(),
        "user": sh("id -un"),
        "locale": os.environ.get("LANG", "") or os.environ.get("LC_ALL", "") or "unset (C)",
        "image": os.environ.get("SAIDOK_IMAGE", "unknown"),
        "image_id": os.environ.get("SAIDOK_IMAGE_ID", "unknown"),
        "base_digest": os.environ.get("SAIDOK_BASE_DIGEST", "unknown"),
        "runner": os.environ.get("SAIDOK_RUNNER", "local"),
        "breaker_version": os.environ.get("SAIDOK_BREAKER_VERSION", "unknown"),
    }
