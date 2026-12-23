#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Exits non-zero on any failure, so the CI pipeline sees it.
set -euo pipefail

DB="app.db"

fail() { echo "sqlite-dump: $*" >&2; exit 1; }

[ -n "${DUMP_PATH:-}" ] || fail "DUMP_PATH is not set"

# sqlite3 silently creates an empty database when the file is missing, so check first.
[ -f "$DB" ] || fail "database file '$DB' not found"
[ -r "$DB" ] || fail "database file '$DB' is not readable"
[ -s "$DB" ] || fail "database file '$DB' is empty"

# Refuse to back up a damaged database.
check="$(sqlite3 -readonly -bail "$DB" 'PRAGMA integrity_check;')" \
  || fail "sqlite3 could not open '$DB'"
[ "$check" = "ok" ] || fail "integrity check failed: $check"

tmp="${DUMP_PATH}.tmp.$$"
trap 'rm -f "$tmp"' EXIT

# Pipe through cat: sqlite3 does not report write errors (e.g. disk full), cat does.
# pipefail makes a sqlite3 failure fail the whole line.
sqlite3 -readonly -bail "$DB" .dump | cat > "$tmp" \
  || fail "dump of '$DB' failed"

# A complete dump is non-empty and ends with COMMIT; (an error ends with ROLLBACK).
[ -s "$tmp" ] || fail "dump is empty"
last="$(tail -n 1 "$tmp")" || fail "could not read dump"
[ "$last" = "COMMIT;" ] || fail "dump is incomplete (last line: $last)"

mv -f "$tmp" "$DUMP_PATH" || fail "could not move dump to '$DUMP_PATH'"
trap - EXIT

echo "sqlite-dump: wrote $(wc -c < "$DUMP_PATH") bytes to $DUMP_PATH"
