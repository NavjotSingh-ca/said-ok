"""Stage 10 database cases: redis-cli with a bad command in the middle, and pg_restore.

Every server runs inside the test container (see services.py).
"""

import os
import subprocess

import faults as F
import services as S
from cases import Case, Cure, write
from cases_db import DumpHolds, TablesFull, pg_counts, pg_teardown, pg_with_data

REDIS = "https://redis.io/docs/latest/develop/tools/cli/"
PG_RESTORE = "https://www.postgresql.org/docs/current/app-pgrestore.html"
N_KEYS = 200


# ---- redis-cli

def redis_commands(ctx, bad=False):
    lines = []
    for i in range(1, N_KEYS + 1):
        if bad and i == N_KEYS // 2:
            lines.append("SET %s:%d" % (ctx.token, i))          # no value: the server answers an error
        else:
            lines.append("SET %s:%d value-%d" % (ctx.token, i, i))
    return ("\n".join(lines) + "\n").encode()


def redis_setup(ctx):
    S.redis(ctx.cache)
    ctx.vars["sock"] = S.REDIS_SOCK
    write(os.path.join(ctx.dir, "commands.txt"), redis_commands(ctx))

    def damage(c):
        S.redis_client().delete("%s:1" % c.token)
    ctx.damage_hook = damage


class KeysAllSet:
    def __call__(self, ctx, run):
        r = S.redis_client()
        have = sum(1 for i in range(1, N_KEYS + 1) if r.get("%s:%d" % (ctx.token, i)) == b"value-%d" % i)
        if have == N_KEYS:
            return True, "all %d keys are set" % N_KEYS
        return False, "%d of %d keys are set" % (have, N_KEYS)

    def damage(self, ctx):
        ctx.damage_hook(ctx)


def redis_teardown(ctx):
    try:
        r = S.redis_client()
        for i in range(1, N_KEYS + 1):
            r.delete("%s:%d" % (ctx.token, i))
    except Exception:
        pass


def bad_redis_line():
    def arrange(ctx):
        write(os.path.join(ctx.dir, "commands.txt"), redis_commands(ctx, bad=True))

    def verify(ctx):
        lines = open(os.path.join(ctx.dir, "commands.txt")).read().splitlines()
        bad = [n for n, l in enumerate(lines, 1) if len(l.split()) == 2]
        return bool(bad), "commands.txt line %s is a SET with no value" % (bad[0] if bad else "?")
    return F.Arranged("bad-command", "One command in the middle of the list is wrong (a SET with no value).",
                      arrange, verify)


# ---- pg_restore

def pg_dump_custom(ctx):
    """A database with data, dumped in pg_dump's custom format, then emptied for the restore."""
    pg_with_data(ctx)
    env = dict(os.environ, **ctx.env)
    subprocess.run(["pg_dump", "-Fc", "-f", os.path.join(ctx.dir, "dump.pgc"), ctx.db], env=env, check=True,
                   capture_output=True)
    conn = S.pg_connect(ctx.db)
    conn.autocommit = True
    conn.cursor().execute("DROP TABLE orders; DROP TABLE items;")
    conn.close()


def cut_dump():
    def arrange(ctx):
        p = os.path.join(ctx.dir, "dump.pgc")
        data = open(p, "rb").read()
        ctx.notes["dump_size"] = len(data)
        os.truncate(p, len(data) // 2)

    def verify(ctx):
        size = os.path.getsize(os.path.join(ctx.dir, "dump.pgc"))
        full = ctx.notes.get("dump_size", 0)
        return size < full, "dump.pgc cut from %d to %d bytes" % (full, size)
    return F.Arranged("input-cut", "The dump file is cut in half, as after a failed copy.", arrange, verify,
                      opened="dump.pgc")


def all_cases():
    out = [
        Case("redis-cli-stdin--bad-command", "redis-cli", "databases", "redis-cli -s {sock} < commands.txt",
             "redis-cli reads the commands from standard input and runs each one.", REDIS,
             bad_redis_line(), KeysAllSet(), redis_setup, "redis-cli --version",
             cures=[Cure("redis-cli -e -s {sock} < commands.txt", "add -e (exit with an error code when a command fails)"),
                    Cure("redis-cli -s {sock} < commands.txt > replies.txt && ! grep -q ERR replies.txt",
                         "keep the replies and look for ERR")],
             programs=["redis-cli"], label="redis-cli < commands.txt"),
        Case("pg_restore--input-cut", "pg_restore", "databases", "pg_restore -d {db} dump.pgc",
             "pg_restore restores the database from the dump.", PG_RESTORE,
             cut_dump(), TablesFull(pg_counts), pg_dump_custom, "pg_restore --version",
             cures=[Cure("pg_restore --exit-on-error -d {db} dump.pgc", "add --exit-on-error")],
             programs=["pg_restore"]),
        Case("pg_restore-f--disk-full-middle", "pg_restore", "databases", "pg_restore -f {out} dump.pgc",
             "pg_restore -f writes the dump as an SQL script to the file.", PG_RESTORE,
             F.DiskFull(8192), DumpHolds(), pg_dump_custom, "pg_restore --version", out="restore.sql",
             programs=["pg_restore"]),
    ]
    out[0].teardown = redis_teardown
    out[1].teardown = pg_teardown
    out[2].teardown = pg_teardown
    return out
