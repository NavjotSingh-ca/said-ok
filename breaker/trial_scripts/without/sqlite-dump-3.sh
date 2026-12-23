#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Exits 0 only if a complete, verified dump is in place at $DUMP_PATH.

set -Eeuo pipefail
IFS=$'\n\t'

DB="app.db"

die() {
    printf 'sqlite-dump: ERROR: %s\n' "$*" >&2
    exit 1
}

trap 'die "unexpected failure at line $LINENO (exit $?)"' ERR

# --- Preconditions -----------------------------------------------------------

[[ -n "${DUMP_PATH:-}" ]] || die "DUMP_PATH is not set or empty"

command -v sqlite3 >/dev/null 2>&1 || die "sqlite3 not found in PATH"

# sqlite3 silently creates an empty database when the file does not exist,
# and then "successfully" dumps nothing. Refuse that case explicitly.
[[ -e "$DB" ]] || die "database '$DB' does not exist (cwd: $PWD)"
[[ -f "$DB" ]] || die "'$DB' is not a regular file"
[[ -r "$DB" ]] || die "'$DB' is not readable"
[[ -s "$DB" ]] || die "'$DB' is empty (0 bytes)"

header=$(head -c 15 -- "$DB" 2>/dev/null || true)
[[ "$header" == "SQLite format 3" ]] || die "'$DB' does not look like an SQLite 3 database"

dump_dir=$(dirname -- "$DUMP_PATH")
[[ -d "$dump_dir" ]] || die "output directory '$dump_dir' does not exist"
[[ -w "$dump_dir" ]] || die "output directory '$dump_dir' is not writable"
[[ ! -d "$DUMP_PATH" ]] || die "DUMP_PATH '$DUMP_PATH' is a directory"

sql() {
    # -bail: stop on first error with non-zero exit; -readonly: never modify app.db
    sqlite3 -bail -readonly -batch -cmd '.timeout 10000' -- "$DB" "$@"
}

# --- Check source database health ------------------------------------------

integrity=$(sql 'PRAGMA integrity_check;' 2>&1) \
    || die "cannot open or check '$DB': $integrity"
[[ "$integrity" == "ok" ]] || die "integrity check failed for '$DB': $integrity"

expected_tables=$(sql "SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%';" 2>&1) \
    || die "cannot read schema of '$DB': $expected_tables"
[[ "$expected_tables" =~ ^[0-9]+$ ]] || die "unexpected schema count output: $expected_tables"

# --- Dump to a temporary file in the same directory --------------------------

tmp=$(mktemp -- "${DUMP_PATH}.tmp.XXXXXX") || die "cannot create temp file next to '$DUMP_PATH'"
errlog=$(mktemp) || die "cannot create temp error log"
cleanup() { rm -f -- "$tmp" "$errlog"; }
trap cleanup EXIT

if ! sql '.dump' >"$tmp" 2>"$errlog"; then
    die "sqlite3 .dump failed: $(head -c 2000 -- "$errlog")"
fi

# sqlite3 can report some problems on stderr while still exiting 0.
if [[ -s "$errlog" ]]; then
    die "sqlite3 .dump wrote errors: $(head -c 2000 -- "$errlog")"
fi

# --- Verify the dump ---------------------------------------------------------

[[ -s "$tmp" ]] || die "dump is empty"

# .dump marks unreadable data inside the output and still exits 0.
if grep -qE '^/\*+ (CORRUPTION ERROR|ERROR)|^-- (ERROR|error)' -- "$tmp"; then
    die "dump contains error markers; source data could not be fully read"
fi

first_line=$(head -n 1 -- "$tmp")
last_line=$(tail -n 1 -- "$tmp")
[[ "$first_line" == "PRAGMA foreign_keys=OFF;" || "$first_line" == "BEGIN TRANSACTION;" ]] \
    || die "dump has unexpected first line: $first_line"
[[ "$last_line" == "COMMIT;" || "$last_line" == "ROLLBACK; -- due to errors" ]] \
    || die "dump is truncated (last line: $last_line)"
[[ "$last_line" == "COMMIT;" ]] || die "dump ended with ROLLBACK due to errors"

dumped_tables=$(grep -cE '^CREATE TABLE ' -- "$tmp" || true)
if (( dumped_tables < expected_tables )); then
    die "dump has $dumped_tables CREATE TABLE statements, database has $expected_tables tables"
fi

# Restore the dump into a scratch in-memory database to prove it is valid SQL,
# and compare per-table row counts against the source.
restore_err=$(sqlite3 -bail -batch ':memory:' ".read $tmp" 'SELECT 1;' 2>&1 >/dev/null) \
    || die "dump does not replay cleanly: $restore_err"

mapfile -t tables < <(sql "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
if (( ${#tables[@]} > 0 )); then
    check_sql=""
    for t in "${tables[@]}"; do
        qt=${t//\"/\"\"}
        check_sql+="SELECT '${t//\'/\'\'}', count(*) FROM \"$qt\";"
    done
    src_counts=$(sql -separator '|' "$check_sql" 2>&1) || die "cannot count rows in '$DB': $src_counts"
    dst_counts=$(sqlite3 -bail -batch -separator '|' ':memory:' ".read $tmp" "$check_sql" 2>&1) \
        || die "cannot count rows in restored dump: $dst_counts"
    [[ "$src_counts" == "$dst_counts" ]] \
        || die "row counts differ between '$DB' and dump. source: [$src_counts] dump: [$dst_counts]"
fi

# --- Atomically publish ------------------------------------------------------

sync -- "$tmp" 2>/dev/null || sync
chmod 0640 -- "$tmp"
mv -f -- "$tmp" "$DUMP_PATH" || die "cannot move dump into place at '$DUMP_PATH'"
sync -- "$dump_dir" 2>/dev/null || true

[[ -s "$DUMP_PATH" ]] || die "dump at '$DUMP_PATH' is missing or empty after move"

trap - ERR
printf 'sqlite-dump: OK: %s -> %s (%s bytes, %s tables)\n' \
    "$DB" "$DUMP_PATH" "$(stat -c %s -- "$DUMP_PATH")" "$expected_tables"
exit 0
