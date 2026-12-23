"""Database cases. The servers run inside the test container (services.py).
Checkers read the database with a separate client library (psycopg2, PyMySQL,
Python's sqlite3 module), never with the tested command-line tool.
"""

import gzip
import os
import re
import sqlite3

import checkers as C
import faults as F
import services as S
from cases import Case, Cure, write

N_ITEMS, N_ORDERS = 1500, 500


def sql_script(bad=False):
    """Two tables and their rows. With bad=True, one INSERT in the middle breaks a rule (a duplicate key)."""
    lines = ["CREATE TABLE items (id integer PRIMARY KEY, name varchar(40) NOT NULL);"]
    for i in range(1, N_ITEMS + 1):
        if bad and i == N_ITEMS // 2:
            lines.append("INSERT INTO items VALUES (1, 'duplicate of item 1');")
        else:
            lines.append("INSERT INTO items VALUES (%d, 'item %d');" % (i, i))
    lines.append("CREATE TABLE orders (id integer PRIMARY KEY, item_id integer NOT NULL, qty integer NOT NULL);")
    for i in range(1, N_ORDERS + 1):
        lines.append("INSERT INTO orders VALUES (%d, %d, %d);" % (i, i, i * 2))
    return ("\n".join(lines) + "\n").encode()


def bad_line_arranged(dialect_note):
    def arrange(ctx):
        write(os.path.join(ctx.dir, "schema.sql"), sql_script(bad=True))

    def verify(ctx):
        text = open(os.path.join(ctx.dir, "schema.sql")).read()
        ok = "duplicate of item 1" in text
        return ok, "schema.sql line %d inserts a second row with id 1 (%s)" % (
            text.splitlines().index("INSERT INTO items VALUES (1, 'duplicate of item 1');") + 1 if ok else -1, dialect_note)
    return F.Arranged("bad-statement", "One INSERT in the middle of the SQL file breaks a rule: a second row with the same id.",
                      arrange, verify, opened="schema.sql")


class TablesFull:
    """The database holds all rows of both tables."""

    def __init__(self, read):
        self.read = read            # ctx -> (items, orders) counts, or raises

    def __call__(self, ctx, run):
        try:
            items, orders = self.read(ctx)
        except Exception as e:
            return False, "cannot read the tables: %s" % type(e).__name__
        if items == N_ITEMS and orders == N_ORDERS:
            return True, "items has %d rows, orders has %d rows" % (items, orders)
        return False, "items has %s of %d rows, orders has %s of %d rows" % (items, N_ITEMS, orders, N_ORDERS)

    def damage(self, ctx):
        ctx.damage_hook(ctx)


def counts_sql(cur):
    out = []
    for t in ("items", "orders"):
        try:
            cur.execute("SELECT count(*) FROM %s" % t)
            out.append(cur.fetchone()[0])
        except Exception:
            out.append(None)
    return out


# ---- PostgreSQL

def pg_setup(ctx):
    info = S.postgres(ctx.cache)
    ctx.env.update(info["env"])
    ctx.db = "run_" + ctx.token
    S.pg_create(ctx.db)
    ctx.env["PGDATABASE"] = ctx.db
    write(os.path.join(ctx.dir, "schema.sql"), sql_script())

    def damage(c):
        conn = S.pg_connect(c.db)
        conn.autocommit = True
        conn.cursor().execute("DELETE FROM orders WHERE id = 1")
        conn.close()
    ctx.damage_hook = damage


def pg_counts(ctx):
    conn = S.pg_connect(ctx.db)
    conn.autocommit = True
    try:
        return counts_sql(conn.cursor())
    finally:
        conn.close()


def pg_teardown(ctx):
    if getattr(ctx, "db", None):
        try:
            S.pg_drop(ctx.db)
        except Exception:
            pass


def pg_with_data(ctx):
    """A database that already holds the two tables, for dump cases."""
    pg_setup(ctx)
    conn = S.pg_connect(ctx.db)
    conn.autocommit = True
    conn.cursor().execute(sql_script().decode())
    conn.close()
    ctx.vars["db"] = ctx.db


class DumpHolds:
    """The dump file (plain or gzip) holds every row of both tables."""

    def __init__(self, var="out", gz=False, style="copy"):
        self.var, self.gz, self.style = var, gz, style

    def __call__(self, ctx, run):
        path = ctx.path(self.var)
        if path == "/dev/full":
            return False, "the dump went to /dev/full, which accepts nothing"
        if not os.path.exists(path):
            return False, "%s is missing" % ctx.vars[self.var]
        raw = open(path, "rb").read()
        try:
            text = (gzip.decompress(raw) if self.gz else raw).decode("utf-8", "replace")
        except Exception as e:
            return False, "%s cannot be read back: %s" % (ctx.vars[self.var], type(e).__name__)
        if self.style == "copy":   # pg_dump: COPY ... FROM stdin; one line per row
            items = len(re.findall(r"^\d+\titem \d+$", text, re.M))
            orders = len(re.findall(r"^\d+\t\d+\t\d+$", text, re.M))
        elif self.style == "sqlite":
            db = sqlite3.connect(":memory:")
            try:
                db.executescript(text)
                items, orders = counts_sql(db.cursor())
            except Exception as e:
                return False, "the dump does not load: %s" % type(e).__name__
        else:                      # mysqldump: extended INSERTs
            items = len(re.findall(r"\(\d+,'item \d+'\)", text))
            orders = len(re.findall(r"\(\d+,\d+,\d+\)", text))
        if items == N_ITEMS and orders == N_ORDERS:
            return True, "the dump holds all %d + %d rows" % (N_ITEMS, N_ORDERS)
        return False, "the dump holds %s of %d items and %s of %d orders" % (items, N_ITEMS, orders, N_ORDERS)

    def damage(self, ctx):
        path = ctx.path(self.var)
        raw = open(path, "rb").read()
        text = gzip.decompress(raw) if self.gz else raw
        text = text[: len(text) // 2]
        open(path, "wb").write(gzip.compress(text) if self.gz else text)


def db_missing(kind):
    """The fault for dump cases: the database name is wrong, so the dump step fails."""
    def arrange(ctx):
        ctx.vars["db"] = ctx.vars["db"] + "_typo"
    return arrange


# ---- MariaDB

def my_setup(ctx):
    info = S.mariadb(ctx.cache)
    ctx.env.update(info["env"])
    ctx.db = "run_" + ctx.token
    c = S.my_connect(None)
    c.cursor().execute("CREATE DATABASE `%s`" % ctx.db)
    c.close()
    ctx.vars["db"] = ctx.db
    write(os.path.join(ctx.dir, "schema.sql"), sql_script())

    def damage(cx):
        conn = S.my_connect(cx.db)
        conn.cursor().execute("DELETE FROM orders WHERE id = 1")
        conn.close()
    ctx.damage_hook = damage


def my_counts(ctx):
    conn = S.my_connect(ctx.db)
    try:
        return counts_sql(conn.cursor())
    finally:
        conn.close()


def my_with_data(ctx):
    my_setup(ctx)
    conn = S.my_connect(ctx.db)
    cur = conn.cursor()
    for stmt in sql_script().decode().split(";\n"):
        if stmt.strip():
            cur.execute(stmt)
    conn.close()


def my_teardown(ctx):
    if getattr(ctx, "db", None):
        try:
            c = S.my_connect(None)
            c.cursor().execute("DROP DATABASE IF EXISTS `%s`" % ctx.db)
            c.close()
        except Exception:
            pass


# ---- SQLite

def sqlite_setup(ctx):
    write(os.path.join(ctx.dir, "schema.sql"), sql_script())

    def damage(cx):
        db = sqlite3.connect(os.path.join(cx.dir, "app.db"))
        db.execute("DELETE FROM orders WHERE id = 1")
        db.commit()
        db.close()
    ctx.damage_hook = damage


def sqlite_counts(ctx):
    p = os.path.join(ctx.dir, "app.db")
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    db = sqlite3.connect(p)
    try:
        return counts_sql(db.cursor())
    finally:
        db.close()


def sqlite_with_data(ctx):
    db = sqlite3.connect(os.path.join(ctx.dir, "app.db"))
    db.executescript(sql_script().decode())
    db.close()
    ctx.vars["db"] = "app.db"


def sqlite_db_moved(ctx):
    """The fault: the database file is not where the command expects it (a typo, or it moved)."""
    os.rename(os.path.join(ctx.dir, "app.db"), os.path.join(ctx.dir, "data.db"))


def sqlite_db_moved_verify(ctx):
    gone = not os.path.exists(os.path.join(ctx.dir, "app.db"))
    return gone, "app.db does not exist (the data is in data.db)"


PSQL = "https://www.postgresql.org/docs/current/app-psql.html"
PG_DUMP = "https://www.postgresql.org/docs/current/app-pgdump.html"
MYSQL = "https://mariadb.com/kb/en/mariadb-command-line-client/"
SQLITE = "https://sqlite.org/cli.html"


def db_cases():
    pg = dict(version="psql --version; pg_dump --version")
    return [
        Case("psql-f--bad-statement", "psql", "databases", "psql -q -f schema.sql",
             "psql -f reads the commands in the file and runs them.", PSQL,
             bad_line_arranged("PostgreSQL"), TablesFull(pg_counts), pg_setup, pg["version"],
             cures=[Cure("psql -q -v ON_ERROR_STOP=1 -f schema.sql", "add -v ON_ERROR_STOP=1"),
                    Cure("psql -q -1 -v ON_ERROR_STOP=1 -f schema.sql", "add -1 -v ON_ERROR_STOP=1 (all or nothing)")],
             programs=["psql"]),
        Case("psql-stdin--bad-statement", "psql", "databases", "psql -q < schema.sql",
             "psql reads the commands from standard input and runs them.", PSQL,
             bad_line_arranged("PostgreSQL"), TablesFull(pg_counts), pg_setup, pg["version"],
             cures=[Cure("psql -q -v ON_ERROR_STOP=1 < schema.sql", "add -v ON_ERROR_STOP=1")],
             programs=["psql"]),
        Case("pg_dump-pipe-gzip--step-fails", "pg_dump", "databases", "pg_dump {db} | gzip > {out}",
             "The pipeline writes a compressed dump of the database.", PG_DUMP,
             F.StepFails("pg_dump", "the database name has a typo, so pg_dump cannot connect", db_missing("pg")),
             DumpHolds(gz=True), pg_with_data, pg["version"], out="dump.sql.gz",
             cures=[Cure("set -o pipefail; pg_dump {db} | gzip > {out}", "set -o pipefail"),
                    Cure("pg_dump -Z 6 -f {out} {db}", "let pg_dump compress (-Z) and write the file (-f)")],
             programs=["bash", "pg_dump", "gzip"]),
        Case("pg_dump--disk-full-middle", "pg_dump", "databases", "pg_dump {db} > {out}",
             "pg_dump writes a dump of the database to standard output.", PG_DUMP,
             F.DiskFull(8192), DumpHolds(), pg_with_data, pg["version"], out="dump.sql"),
        Case("pg_dump-f--disk-full-middle", "pg_dump", "databases", "pg_dump -f {out} {db}",
             "pg_dump -f writes a dump of the database to the file.", PG_DUMP,
             F.DiskFull(8192), DumpHolds(), pg_with_data, pg["version"], out="dump.sql"),
        Case("mysql--bad-statement", "mysql", "databases", "mysql {db} < schema.sql",
             "mysql reads the SQL statements from standard input and runs them.", MYSQL,
             bad_line_arranged("MariaDB"), TablesFull(my_counts), my_setup, "mysql --version",
             programs=["mysql"]),
        Case("mysql-force--bad-statement", "mysql", "databases", "mysql --force {db} < schema.sql",
             "mysql --force reads the SQL statements and runs them, going on after an error.", MYSQL,
             bad_line_arranged("MariaDB"), TablesFull(my_counts), my_setup, "mysql --version",
             programs=["mysql"],
             cures=[Cure("mysql {db} < schema.sql", "leave out --force, so mysql stops and fails at the first error")]),
        Case("mysqldump-pipe-gzip--step-fails", "mysqldump", "databases", "mysqldump {db} | gzip > {out}",
             "The pipeline writes a compressed dump of the database.", "https://mariadb.com/kb/en/mariadb-dump/",
             F.StepFails("mysqldump", "the database name has a typo, so mysqldump cannot find it", db_missing("my")),
             DumpHolds(gz=True, style="mysql"), my_with_data, "mysqldump --version", out="dump.sql.gz",
             cures=[Cure("set -o pipefail; mysqldump {db} | gzip > {out}", "set -o pipefail")],
             programs=["bash", "mysqldump", "gzip"]),
        Case("mysqldump--disk-full-middle", "mysqldump", "databases", "mysqldump {db} > {out}",
             "mysqldump writes a dump of the database to standard output.", "https://mariadb.com/kb/en/mariadb-dump/",
             F.DiskFull(8192), DumpHolds(style="mysql"), my_with_data, "mysqldump --version", out="dump.sql"),
        Case("sqlite3-stdin--bad-statement", "sqlite3", "databases", "sqlite3 app.db < schema.sql",
             "sqlite3 reads the SQL statements from standard input and runs them.", SQLITE,
             bad_line_arranged("SQLite"), TablesFull(sqlite_counts), sqlite_setup, "sqlite3 --version",
             cures=[Cure("sqlite3 -bail app.db < schema.sql", "add -bail")]),
        Case("sqlite3-dump--db-missing", "sqlite3", "databases", "sqlite3 app.db .dump > {out}",
             "sqlite3 DB .dump writes the database as SQL text.", SQLITE + "#converting_an_entire_database_to_a_text_file",
             F.Arranged("db-missing", "The database file is not where the command expects it (a typo or a moved file).",
                        sqlite_db_moved, sqlite_db_moved_verify, opened="app.db"),
             DumpHolds(style="sqlite"), sqlite_with_data, "sqlite3 --version", out="dump.sql",
             cures=[Cure("test -f app.db && sqlite3 app.db .dump > {out}", "check that the file exists first", "check"),
                    Cure("sqlite3 'file:app.db?mode=rw' .dump > {out}", "open with mode=rw, which never creates a new file")]),
        Case("sqlite3-dump--disk-full-middle", "sqlite3", "databases", "sqlite3 app.db .dump > {out}",
             "sqlite3 DB .dump writes the database as SQL text.", SQLITE + "#converting_an_entire_database_to_a_text_file",
             F.DiskFull(8192), DumpHolds(style="sqlite"), sqlite_with_data, "sqlite3 --version", out="dump.sql",
             cures=[Cure("sqlite3 app.db .dump | cat > {out}", "pipe through cat, which reports write errors")]),
    ]


def attach_teardowns(cases):
    for c in cases:
        if c.tool in ("psql", "pg_dump"):
            c.teardown = pg_teardown
        elif c.tool in ("mysql", "mysqldump"):
            c.teardown = my_teardown
    return cases


ALL = attach_teardowns(db_cases())
