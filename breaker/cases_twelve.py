"""Stage 10, fourth round: scp to a full disk, against our own SSH server.

The SSH server (sshd) runs inside the throwaway container, as the same ordinary user,
on 127.0.0.1:2222, with a host key and a login key made for this run. The copy goes
from the run folder to the small disk through it, so the fault is on the remote side,
as when the server's disk is full.
"""

import os
import shutil
import socket
import subprocess
import time

import checkers as C
import faults as F
from cases import TEXT, Case, Cure, expect, write

PORT = 2222
SCP = "https://man.openbsd.org/scp"
SSH_OPTS = ("-q -P %d -i key -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "
            "-o BatchMode=yes" % PORT)


def sshd_path():
    for p in ("/usr/sbin/sshd", "/usr/bin/sshd"):
        if os.path.exists(p):
            return p
    return shutil.which("sshd") or "/usr/sbin/sshd"


def port_free():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORT)) != 0


def scp_setup(ctx):
    d = ctx.dir
    write(os.path.join(d, "data.txt"), TEXT)
    ctx.expected = TEXT
    # The remote side starts in the home folder, so the target is given as a full path.
    ctx.vars["out"] = os.path.join(d, "out.txt")
    for name in ("host", "key"):
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "saidok", "-f", os.path.join(d, name)],
                       check=True, capture_output=True)
    write(os.path.join(d, "authorized_keys"), open(os.path.join(d, "key.pub"), "rb").read())
    os.chmod(os.path.join(d, "authorized_keys"), 0o600)
    cfg = ("Port %d\nListenAddress 127.0.0.1\nHostKey %s/host\nPidFile %s/sshd.pid\nAuthorizedKeysFile %s/authorized_keys\n"
           "PasswordAuthentication no\nKbdInteractiveAuthentication no\nUsePAM no\nStrictModes no\n"
           "Subsystem sftp internal-sftp\n" % (PORT, d, d, d))
    write(os.path.join(d, "sshd_config"), cfg.encode())
    for _ in range(100):
        if port_free():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("port %d is still in use from an earlier run" % PORT)
    r = subprocess.run([sshd_path(), "-f", os.path.join(d, "sshd_config"), "-E", os.path.join(d, "sshd.log")],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0:
        raise RuntimeError("sshd did not start: " + r.stderr[-400:])
    for _ in range(100):
        if not port_free():
            return
        time.sleep(0.05)
    raise RuntimeError("sshd started but does not listen")


def scp_teardown(ctx):
    import signal
    try:
        pid = int(open(os.path.join(ctx.dir, "sshd.pid")).read().strip())
        os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        pass
    for _ in range(100):
        if port_free():
            return
        time.sleep(0.1)


class RemoteDiskFull(F.DiskFull):
    """The disk is full on the receiving side. The writes there are made by our SSH server,
    which strace does not follow (it is not a child of the command), so the proof is the
    disk itself: nearly full before the run, full after it, and the target file was touched."""

    def proof(self, ctx, run):
        st = os.statvfs(F.SMALL_DISK)
        after = st.f_bavail * st.f_frsize
        before = ctx.notes.get("free_bytes_before_run") or 0
        touched = os.path.exists(ctx.vars["out"])
        ok = before <= max(self.free, 4096) + 65536 and after < 65536 and touched
        return ok, ["free bytes before run: %s, after: %d" % (before, after),
                    "the target file %s after the run" % ("exists" if touched else "does not exist")]


def scp_cases():
    out = []
    for flag, what in (("", "scp (SFTP protocol, the default)"), ("-O ", "scp -O (the old SCP protocol)")):
        cmd = "scp %s%s data.txt 127.0.0.1:{out}" % (flag, SSH_OPTS)
        for fault in (RemoteDiskFull(0), RemoteDiskFull(8192)):
            c = Case("scp-%s--%s" % ("legacy" if flag else "sftp", fault.id), "scp", "files", cmd,
                     "scp copies the file to the other machine.", SCP,
                     fault, C.OutputEquals(), scp_setup, "ssh -V 2>&1",
                     out="out.txt", programs=["scp", "ssh", "sshd"],
                     cures=[Cure(cmd + " && ssh %s 127.0.0.1 \"cat {out}\" | cmp -s - data.txt"
                                 % SSH_OPTS.replace("-P", "-p"),
                                 "read the copy back over ssh and compare it", "check")],
                     label="scp %sdata.txt server:out.txt" % flag)
            c.teardown = scp_teardown
            c.time_limit = 60
            out.append(c)
    return out


def add_cures(by_id):
    # GNU make 3.81 (macOS) has no .SHELLFLAGS; a SHELL with an option works there.
    c = by_id.get("make-pipe--step-fails")
    if c and all("'/bin/bash -o pipefail'" not in x.command for x in c.cures):
        c.cures = list(c.cures) + [Cure("make SHELL='/bin/bash -o pipefail'",
                                        "make SHELL='/bin/bash -o pipefail' (also works with GNU make 3.81, as on macOS)")]


def all_cases():
    return scp_cases()
