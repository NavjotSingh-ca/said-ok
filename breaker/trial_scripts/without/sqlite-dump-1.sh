#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
#
# It exits 0 only when every check passes:
#   - app.db exists, is a real SQLite 3 file and passes integrity_check
#   - the dump finished cleanly: no errors, ends with COMMIT
#   - the dump restores into a fresh database, which passes integrity_check
#     and has the same row count in every table as the source had in the
#     same read transaction the dump was taken in
#   - the dump was written in full and moved into place atomically
# On any failure it exits non-zero and leaves an existing "$DUMP_PATH" as it was.

set -Eeuo pipefail
umask 077

DB="app.db"
TIMEOUT_MS=15000

log() { printf 'sqlite-dump: %s\n' "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }
trap 'die "command failed (exit $?) at line $LINENO: $BASH_COMMAND"' ERR

# ---- preconditions ----------------------------------------------------------
[[ -n "${DUMP_PATH:-}" ]] || die "DUMP_PATH is not set or is empty"
command -v sqlite3 >/dev/null 2>&1 || die "sqlite3 is not installed"

[[ -e "$DB" ]] || die "database '$DB' not found in $(pwd)"
[[ -f "$DB" ]] || die "'$DB' is not a regular file"
[[ -r "$DB" ]] || die "'$DB' is not readable"
[[ -s "$DB" ]] || die "'$DB' is empty (0 bytes)"
header="$(head -c 15 -- "$DB")"
[[ "$header" == "SQLite format 3" ]] || die "'$DB' is not a SQLite 3 database"

[[ ! -d "$DUMP_PATH" ]] || die "DUMP_PATH '$DUMP_PATH' is a directory"
db_real="$(realpath -- "$DB")"
dump_real="$(realpath -m -- "$DUMP_PATH")"
[[ "$db_real" != "$dump_real" ]] || die "DUMP_PATH points at the database itself"

dest_dir="$(dirname -- "$dump_real")"
mkdir -p -- "$dest_dir" || die "cannot create directory '$dest_dir'"
[[ -w "$dest_dir" ]] || die "directory '$dest_dir' is not writable"

# ---- temp files (cleaned up on any exit) -----------------------------------
work="$(mktemp -d "${TMPDIR:-/tmp}/sqlite-dump.XXXXXX")"
tmp_dump=""
cleanup() {
  rm -rf -- "$work"
  [[ -n "$tmp_dump" ]] && rm -f -- "$tmp_dump"
  return 0
}
trap cleanup EXIT
[[ "$work" != *"'"* ]] || die "temp directory path contains a quote: $work"

# Temp dump in the destination directory, so the final mv is atomic.
tmp_dump="$(mktemp -- "$dest_dir/.$(basename -- "$dump_real").tmp.XXXXXX")"

ro_sqlite() { sqlite3 -readonly -bail -batch -cmd ".timeout $TIMEOUT_MS" "$@"; }

# ---- check the source ------------------------------------------------------
if ! check="$(ro_sqlite "$DB" 'PRAGMA integrity_check;' 2>"$work/check.err")"; then
  die "integrity check could not run on '$DB': $(cat "$work/check.err")"
fi
[[ ! -s "$work/check.err" ]] || die "integrity check reported: $(cat "$work/check.err")"
[[ "$check" == "ok" ]] || die "'$DB' failed integrity_check: $check"

# Build one query that lists the row count of every ordinary table.
# (Virtual tables are skipped; their shadow tables are counted.)
count_sql_query="
SELECT group_concat(
         'SELECT ' || quote(name) || ' AS t, count(*) AS n FROM \"' || replace(name, '\"', '\"\"') || '\"',
         ' UNION ALL ')
  FROM (SELECT name FROM sqlite_schema
         WHERE type = 'table'
           AND name NOT LIKE 'sqlite_%'
           AND sql NOT LIKE 'CREATE VIRTUAL TABLE%'
         ORDER BY name);"
if ! count_query="$(ro_sqlite "$DB" "$count_sql_query" 2>"$work/q.err")"; then
  die "could not read the schema of '$DB': $(cat "$work/q.err")"
fi
[[ ! -s "$work/q.err" ]] || die "reading the schema reported: $(cat "$work/q.err")"
if [[ -z "$count_query" ]]; then
  log "WARNING: '$DB' has no tables; the dump will hold no data"
  count_query="SELECT 'no-tables', 0"
fi
count_query="SELECT t, n FROM ($count_query) ORDER BY t;"

# ---- dump ------------------------------------------------------------------
# Dump and row counts are taken inside one read transaction, so they describe
# the same snapshot even if something else writes to app.db meanwhile.
cat >"$work/dump.sql" <<EOF
.bail on
BEGIN;
.dump
.output '$work/src_counts.txt'
$count_query
.output stdout
COMMIT;
EOF

if ! ro_sqlite "$DB" <"$work/dump.sql" >"$tmp_dump" 2>"$work/dump.err"; then
  die "sqlite3 .dump failed: $(cat "$work/dump.err")"
fi
[[ ! -s "$work/dump.err" ]] || die "sqlite3 .dump reported errors: $(cat "$work/dump.err")"
[[ -s "$tmp_dump" ]] || die "dump is empty"
[[ -s "$work/src_counts.txt" ]] || die "row counts of '$DB' were not written"

# .dump can exit 0 yet write error markers into the output on a damaged database.
if grep -qE '^/\*+ ERROR:|ROLLBACK; -- due to errors' -- "$tmp_dump"; then
  die "dump contains error markers; '$DB' could not be read in full"
fi
last_line="$(tail -n 1 -- "$tmp_dump")"
[[ "$last_line" == "COMMIT;" ]] || die "dump is truncated (last line: '$last_line')"

# ---- verify by restoring ---------------------------------------------------
verify_db="$work/verify.db"
if ! sqlite3 -bail -batch "$verify_db" <"$tmp_dump" >/dev/null 2>"$work/restore.err"; then
  die "dump does not restore cleanly: $(cat "$work/restore.err")"
fi
[[ ! -s "$work/restore.err" ]] || die "restoring the dump reported: $(cat "$work/restore.err")"

if ! vcheck="$(sqlite3 -bail -batch "$verify_db" 'PRAGMA integrity_check;' 2>"$work/vcheck.err")"; then
  die "integrity check of the restored copy failed to run: $(cat "$work/vcheck.err")"
fi
[[ "$vcheck" == "ok" ]] || die "restored copy failed integrity_check: $vcheck"

if ! sqlite3 -bail -batch "$verify_db" "$count_query" >"$work/dst_counts.txt" 2>"$work/count.err"; then
  die "could not count rows in the restored copy: $(cat "$work/count.err")"
fi
[[ ! -s "$work/count.err" ]] || die "counting rows in the restored copy reported: $(cat "$work/count.err")"
if ! cmp -s -- "$work/src_counts.txt" "$work/dst_counts.txt"; then
  log "row counts differ between '$DB' and the restored dump:"
  diff -- "$work/src_counts.txt" "$work/dst_counts.txt" >&2 || true
  die "dump does not match the source database"
fi

# ---- put it in place -------------------------------------------------------
sync -- "$tmp_dump" || die "could not flush the dump to disk"
chmod 600 -- "$tmp_dump"
mv -f -- "$tmp_dump" "$dump_real" || die "could not move the dump to '$dump_real'"
tmp_dump=""
sync -- "$dest_dir" 2>/dev/null || sync

size="$(stat -c %s -- "$dump_real")"
tables="$(grep -c . -- "$work/src_counts.txt" || true)"
log "OK: dumped '$DB' to '$dump_real' ($size bytes, $tables table(s), verified by restore)"
exit 0
