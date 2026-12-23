"""Database servers for the tests, started inside the test container, as the
ordinary test user, on Unix sockets only (no network port at all).

Each server is started once per container, the first time a case needs it,
and stopped when the container's run ends.
"""

import atexit
import glob
import os
import shutil
import subprocess
import time

STARTED = {}
PG_SOCK = "/tmp/saidok-pg"
MY_SOCK = "/tmp/saidok-mysql.sock"
REDIS_SOCK = "/tmp/saidok-redis.sock"


def _bin(name, patterns):
    p = shutil.which(name)
    if p:
        return p
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    raise RuntimeError("cannot find %s" % name)


def _run(argv, **kw):
    r = subprocess.run(argv, capture_output=True, text=True, timeout=180, **kw)
    if r.returncode != 0:
        raise RuntimeError("%s failed: %s %s" % (argv[0], r.stdout[-1500:], r.stderr[-1500:]))
    return r


def postgres(cache):
    if "pg" in STARTED:
        return STARTED["pg"]
    initdb = _bin("initdb", ["/usr/lib/postgresql/*/bin/initdb", "/usr/libexec/postgresql*/initdb"])
    pg_ctl = os.path.join(os.path.dirname(initdb), "pg_ctl")
    data = os.path.join(cache, "pgdata")
    os.makedirs(PG_SOCK, exist_ok=True)
    if not os.path.exists(os.path.join(data, "PG_VERSION")):
        _run([initdb, "-D", data, "-A", "trust", "-U", "runner", "--no-sync"])
    _run([pg_ctl, "-D", data, "-l", os.path.join(cache, "pg.log"), "-w", "-o",
          "-k %s -c listen_addresses='' -c fsync=off" % PG_SOCK, "start"])
    atexit.register(lambda: subprocess.run([pg_ctl, "-D", data, "-m", "fast", "stop"], capture_output=True))
    info = {"env": {"PGHOST": PG_SOCK, "PGUSER": "runner"},
            "version": _run([os.path.join(os.path.dirname(initdb), "postgres"), "--version"]).stdout.strip()}
    STARTED["pg"] = info
    return info


def pg_connect(dbname):
    import psycopg2
    return psycopg2.connect(host=PG_SOCK, user="runner", dbname=dbname)


def pg_create(name):
    c = pg_connect("postgres")
    c.autocommit = True
    c.cursor().execute('CREATE DATABASE "%s"' % name)
    c.close()


def pg_drop(name):
    c = pg_connect("postgres")
    c.autocommit = True
    c.cursor().execute('DROP DATABASE IF EXISTS "%s"' % name)
    c.close()


def mariadb(cache):
    if "my" in STARTED:
        return STARTED["my"]
    install = _bin("mariadb-install-db", ["/usr/bin/mysql_install_db", "/usr/bin/mariadb-install-db"])
    server = _bin("mariadbd", ["/usr/sbin/mariadbd", "/usr/sbin/mysqld", "/usr/bin/mariadbd"])
    data = os.path.join(cache, "mysqldata")
    if not os.path.exists(os.path.join(data, "mysql")):
        _run([install, "--no-defaults", "--datadir=" + data, "--user=runner",
              "--auth-root-authentication-method=socket", "--skip-test-db"])
    proc = subprocess.Popen([server, "--no-defaults", "--datadir=" + data, "--socket=" + MY_SOCK,
                             "--skip-networking", "--pid-file=" + os.path.join(cache, "mysql.pid"),
                             "--log-error=" + os.path.join(cache, "mysql.err"), "--innodb-flush-log-at-trx-commit=0"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    atexit.register(proc.terminate)
    for _ in range(120):
        if os.path.exists(MY_SOCK):
            try:
                my_connect(None).close()
                break
            except Exception:
                pass
        time.sleep(0.5)
    else:
        raise RuntimeError("mariadb did not start")
    # mariadb-install-db --user=runner already lets the OS user runner log in
    # through the socket with full rights; the loop above connected as runner.
    # The client tools read the socket path from the system's my.cnf, which points
    # elsewhere; the user's own ~/.my.cnf is read last and wins.
    with open(os.path.expanduser("~/.my.cnf"), "w") as f:
        f.write("[client]\nsocket=%s\n" % MY_SOCK)
    v = _run([server, "--version"]).stdout.strip()
    info = {"env": {"MYSQL_UNIX_PORT": MY_SOCK, "USER": "runner"}, "version": v}
    STARTED["my"] = info
    return info


def my_connect(db, user="runner"):
    import pymysql
    return pymysql.connect(unix_socket=MY_SOCK, user=user, database=db, autocommit=True)


def redis(cache):
    if "redis" in STARTED:
        return STARTED["redis"]
    server = _bin("redis-server", [])
    _run([server, "--port", "0", "--unixsocket", REDIS_SOCK, "--daemonize", "yes", "--dir", cache,
          "--save", "", "--appendonly", "no", "--pidfile", os.path.join(cache, "redis.pid")])
    for _ in range(60):
        if os.path.exists(REDIS_SOCK):
            break
        time.sleep(0.2)
    atexit.register(lambda: subprocess.run(["redis-cli", "-s", REDIS_SOCK, "shutdown", "nosave"], capture_output=True))
    info = {"env": {}, "version": _run([server, "--version"]).stdout.strip()}
    STARTED["redis"] = info
    return info


def redis_client():
    import redis as r
    return r.Redis(unix_socket_path=REDIS_SOCK)
