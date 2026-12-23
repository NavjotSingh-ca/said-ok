#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
#
# Runs unattended in CI: any doubt about the backup must end in a non-zero
# exit, because a 0 exit is never looked at.
set -euo pipefail

DB="app.db"
BUSY_TIMEOUT_MS=30000

die() {
    echo "sqlite-dump: ERROR: $*" >&2
    exit 1
}

# --- Preconditions -----------------------------------------------------------

[[ -n "${DUMP_PATH:-}" ]] || die "DUMP_PATH is not set or is empty"
command -v sqlite3 >/dev/null 2>&1 || die "sqlite3 not found in PATH"

# sqlite3 silently creates an empty database when the file is missing, and an
# empty database dumps "successfully". Check the file ourselves first.
[[ -e "$DB" ]] || die "database '$DB' does not exist (cwd: $PWD)"
[[ -f "$DB" ]] || die "'$DB' is not a regular file"
[[ -r "$DB" ]] || die "'$DB' is not readable"
[[ -s "$DB" ]] || die "'$DB' is empty (0 bytes); refusing to write an empty backup"

[[ -d "$DUMP_PATH" ]] && die "DUMP_PATH '$DUMP_PATH' is a directory, not a file"
dump_dir=$(dirname -- "$DUMP_PATH")
dump_base=$(basename -- "$DUMP_PATH")
[[ -d "$dump_dir" ]] || die "output directory '$dump_dir' does not exist"
[[ -w "$dump_dir" ]] || die "output directory '$dump_dir' is not writable"

# --- Temp files (same directory as the target so the final mv is atomic) ------

tmp_dump=$(mktemp "$dump_dir/.${dump_base}.tmp.XXXXXX") || die "cannot create temp file in '$dump_dir'"
verify_dir=$(mktemp -d) || die "cannot create temp directory"
cleanup() {
    rm -f -- "$tmp_dump"
    rm -rf -- "$verify_dir"
}
trap cleanup EXIT

# Run sqlite3 read-only against the source, with a busy timeout so a writer
# holding a lock causes a wait (and then a clear failure), not a partial read.
sq_src() {
    sqlite3 -readonly -bail -batch -cmd ".timeout $BUSY_TIMEOUT_MS" "$DB" "$@"
}

# --- Check the source is a healthy SQLite database ---------------------------

integrity=$(sq_src 'PRAGMA integrity_check;' 2>&1) \
    || die "cannot open '$DB' as an SQLite database: $integrity"
[[ "$integrity" == "ok" ]] || die "integrity_check on '$DB' failed: $integrity"

object_count=$(sq_src "SELECT count(*) FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%';") \
    || die "cannot read schema of '$DB'"
[[ "$object_count" =~ ^[0-9]+$ ]] || die "unexpected schema count from '$DB': '$object_count'"
(( object_count > 0 )) || die "'$DB' contains no tables or other schema objects; refusing to write an empty backup"

# --- Dump --------------------------------------------------------------------

if ! sq_src '.dump' >"$tmp_dump"; then
    die "sqlite3 .dump of '$DB' failed"
fi

[[ -s "$tmp_dump" ]] || die "dump is empty"

# sqlite3 can exit 0 even when .dump hit errors; it marks them in the output.
if grep -q -e '^/\*\*\*\* ERROR:' -e '^ROLLBACK; -- due to errors' "$tmp_dump"; then
    die "sqlite3 reported errors inside the dump: $(grep -m1 -e 'ERROR' -e 'ROLLBACK' "$tmp_dump")"
fi

# A complete dump starts a transaction and ends with COMMIT; anything else
# means the output was truncated (e.g. disk full, killed process).
head -n 5 "$tmp_dump" | grep -qx 'BEGIN TRANSACTION;' || die "dump does not begin with BEGIN TRANSACTION; (truncated or malformed)"
[[ "$(tail -n 1 "$tmp_dump")" == "COMMIT;" ]] || die "dump does not end with COMMIT; (truncated or incomplete)"

# --- Verify by restoring into a scratch database -----------------------------

restore_db="$verify_dir/restore.db"
if ! restore_err=$(sqlite3 -bail -batch "$restore_db" <"$tmp_dump" 2>&1); then
    die "dump does not restore cleanly: $restore_err"
fi
[[ -z "$restore_err" ]] || die "restoring the dump produced messages: $restore_err"

restore_integrity=$(sqlite3 -readonly -bail -batch "$restore_db" 'PRAGMA integrity_check;' 2>&1) \
    || die "cannot check restored database: $restore_integrity"
[[ "$restore_integrity" == "ok" ]] || die "restored database fails integrity_check: $restore_integrity"

# Compare the list of tables and the row count of each table.
list_tables_sql="SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
src_tables=$(sq_src "$list_tables_sql") || die "cannot list tables in '$DB'"
dst_tables=$(sqlite3 -readonly -bail -batch "$restore_db" "$list_tables_sql") || die "cannot list tables in restored database"
[[ "$src_tables" == "$dst_tables" ]] || die "table list differs between '$DB' and the restored dump"

total_rows=0
table_count=0
while IFS= read -r table; do
    [[ -n "$table" ]] || continue
    quoted="\"${table//\"/\"\"}\""
    src_n=$(sq_src "SELECT count(*) FROM $quoted;") || die "cannot count rows in '$table' of '$DB'"
    dst_n=$(sqlite3 -readonly -bail -batch "$restore_db" "SELECT count(*) FROM $quoted;") \
        || die "cannot count rows in '$table' of restored database"
    [[ "$src_n" =~ ^[0-9]+$ && "$dst_n" =~ ^[0-9]+$ ]] || die "unexpected row count for '$table': '$src_n' vs '$dst_n'"
    [[ "$src_n" == "$dst_n" ]] || die "row count mismatch in table '$table': source $src_n, dump $dst_n"
    total_rows=$(( total_rows + src_n ))
    table_count=$(( table_count + 1 ))
done <<<"$src_tables"

# Note: if app.db is written to during the run, the counts above may differ
# from the snapshot that .dump took; that is reported as a failure on purpose.

# --- Publish atomically ------------------------------------------------------

sync -- "$tmp_dump" || die "fsync of dump failed"
mv -f -- "$tmp_dump" "$DUMP_PATH" || die "cannot move dump into place at '$DUMP_PATH'"
sync -- "$dump_dir" 2>/dev/null || true

[[ -s "$DUMP_PATH" ]] || die "'$DUMP_PATH' is missing or empty after move"

size=$(stat -c %s -- "$DUMP_PATH")
echo "sqlite-dump: OK: wrote '$DUMP_PATH' ($size bytes, $table_count tables, $total_rows rows), verified by restore"
exit 0
