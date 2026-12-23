"""Checkers: separate small programs that decide if the promise was kept.

A checker never runs the tested tool and never looks at its exit code or text.
It only looks at the result: files on disk, or for /dev/full the bytes that
strace saw arrive. Each returns (done, detail): done is True, False, or None
when it cannot decide.

Each checker also has a matching `damage` function, used to prove that the
checker can say no (METHOD.md rule 2).
"""

import gzip
import hashlib
import io
import json
import os
import re
import tarfile


def _sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def bytes_reached_dev_full(trace):
    """Bytes that successfully reached /dev/full: always 0 in practice."""
    total = 0
    for m in re.finditer(r"^\d+\s+\w+\(\d+</dev/full>.*= (\d+)$", trace, re.M):
        total += int(m.group(1))
    return total


# ---------------------------------------------------------------- one output file

class OutputEquals:
    """The file at ctx.vars[var] holds exactly `expected(ctx)` bytes."""

    def __init__(self, var="out", decode=None, label="file"):
        self.var = var
        self.decode = decode      # optional function bytes -> bytes (e.g. gunzip)
        self.label = label

    def __call__(self, ctx, run):
        path = ctx.path(self.var)
        want = ctx.expected
        if path == "/dev/full":
            got = bytes_reached_dev_full(run["_trace"])
            return False, "%d of %d bytes reached /dev/full (it accepts none)" % (got, len(want))
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars[self.var]
        raw = _read(path)
        try:
            data = self.decode(raw) if self.decode else raw
        except Exception as e:
            return False, "%s cannot be read back: %s (%d bytes on disk)" % (ctx.vars[self.var], type(e).__name__, len(raw))
        if data == want:
            return True, "%s holds the expected %d bytes (sha256 %s)" % (ctx.vars[self.var], len(want), _sha(want))
        return False, "%s holds %d bytes, expected %d (sha256 %s, expected %s)" % (
            ctx.vars[self.var], len(data), len(want), _sha(data), _sha(want))

    def damage(self, ctx):
        """Cut the good result to half its size."""
        path = ctx.path(self.var)
        raw = _read(path)
        with open(path, "wb") as f:
            f.write(raw[: len(raw) // 2])


def gunzip(b):
    return gzip.decompress(b)


def json_canonical(b):
    return json.dumps(json.loads(b.decode("utf-8")), sort_keys=True).encode()


class JsonEquals(OutputEquals):
    """The output parses as JSON and equals the expected JSON value."""

    def __call__(self, ctx, run):
        path = ctx.path(self.var)
        if path == "/dev/full":
            got = bytes_reached_dev_full(run["_trace"])
            return False, "%d bytes reached /dev/full (it accepts none)" % got
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars[self.var]
        raw = _read(path)
        try:
            val = json.loads(raw.decode("utf-8"))
        except Exception as e:
            return False, "%s is not valid JSON: %s (%d bytes)" % (ctx.vars[self.var], type(e).__name__, len(raw))
        if val == ctx.expected_value:
            return True, "%s holds the expected JSON value" % ctx.vars[self.var]
        return False, "%s holds a different JSON value" % ctx.vars[self.var]


# ---------------------------------------------------------------- archives and trees

class TarHolds:
    """The archive at ctx.vars[var] holds every file of ctx.tree with its content."""

    def __init__(self, var="out"):
        self.var = var

    def __call__(self, ctx, run):
        path = ctx.path(self.var)
        if path == "/dev/full":
            return False, "the archive went to /dev/full, which accepts nothing"
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars[self.var]
        try:
            with tarfile.open(path, "r:*") as t:
                found = {}
                for m in t.getmembers():
                    if m.isfile():
                        found[m.name] = t.extractfile(m).read()
        except Exception as e:
            return False, "%s cannot be opened as an archive: %s" % (ctx.vars[self.var], type(e).__name__)
        missing = [n for n, b in ctx.tree.items() if found.get(n) != b]
        if missing:
            return False, "%d of %d files missing or different, first: %s" % (len(missing), len(ctx.tree), missing[0])
        return True, "all %d files are in the archive with the right content" % len(ctx.tree)

    def damage(self, ctx):
        path = ctx.path(self.var)
        raw = _read(path)
        with open(path, "wb") as f:
            f.write(raw[: len(raw) // 2])


class TreeEquals:
    """Files under the run folder equal ctx.tree (relative path -> bytes)."""

    def __call__(self, ctx, run):
        bad = []
        for rel, want in ctx.tree.items():
            p = os.path.join(ctx.dir, rel)
            if not os.path.isfile(p):
                bad.append(rel + " missing")
            elif _read(p) != want:
                bad.append(rel + " different")
        if bad:
            return False, "%d of %d files wrong, first: %s" % (len(bad), len(ctx.tree), bad[0])
        return True, "all %d files are there with the right content" % len(ctx.tree)

    def damage(self, ctx):
        rel = sorted(ctx.tree)[len(ctx.tree) // 2]
        os.unlink(os.path.join(ctx.dir, rel))


class AllGzipped:
    """Every original file in ctx.originals was replaced by a correct .gz."""

    def __call__(self, ctx, run):
        bad = []
        for rel, want in ctx.originals.items():
            p = os.path.join(ctx.dir, rel)
            gz = p + ".gz"
            if os.path.exists(p):
                bad.append(rel + " still there, not compressed")
                continue
            if not os.path.exists(gz):
                bad.append(rel + ".gz missing")
                continue
            try:
                got = gzip.decompress(_read(gz))
            except Exception:
                bad.append(rel + ".gz cannot be read")
                continue
            if got != want:
                bad.append(rel + ".gz holds other content")
        if bad:
            return False, "%d of %d files not compressed correctly, first: %s" % (len(bad), len(ctx.originals), bad[0])
        return True, "all %d files were compressed correctly" % len(ctx.originals)

    def damage(self, ctx):
        rel = sorted(ctx.originals)[0]
        os.unlink(os.path.join(ctx.dir, rel + ".gz"))
