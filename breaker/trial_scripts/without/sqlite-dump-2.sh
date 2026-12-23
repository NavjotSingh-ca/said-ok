#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Runs unattended in CI: exit 0 only if a complete, verified dump is in place.

set -Eeuo pipefail
IFS=$'\n\t'
umask 077

DB="app.db"

log()  { printf '%s sqlite-dump: %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >&2; }
fail() { log "ERROR: $*"; exit 1; }

trap 'rc=$?; log "ERROR: command failed (exit $rc) at line $LINENO: $BASH_COMMAND"; exit $rc' ERR

# --- Preconditions -----------------------------------------------------------
command -v sqlite3 >/dev/null 2>&1 || fail "sqlite3 not found in PATH"

[[ -n "${DUMP_PATH:-}" ]] || fail "DUMP_PATH is not set or empty"

# sqlite3 silently creates an empty database if the file is missing,
# which would produce a "successful" empty dump. Refuse that.
[[ -e "$DB" ]] || fail "database '$DB' does not exist (cwd: $PWD)"
[[ -f "$DB" ]] || fail "database '$DB' is not a regular file"
[[ -r "$DB" ]] || fail "database '$DB' is not readable"
[[ -s "$DB" ]] || fail "database '$DB' is empty (0 bytes)"

# Check the SQLite header so a non-database file is not "dumped" as nothing.
header=$(head -c 15 -- "$DB" | tr -d '\0')
[[ "$header" == "SQLite format 3" ]] || fail "'$DB' is not an SQLite 3 database"

dump_dir=$(dirname -- "$DUMP_PATH")
[[ -d "$dump_dir" ]] || fail "output directory '$dump_dir' does not exist"
[[ -w "$dump_dir" ]] || fail "output directory '$dump_dir' is not writable"
[[ ! -d "$DUMP_PATH" ]] || fail "DUMP_PATH '$DUMP_PATH' is a directory"

# --- Temp files (same filesystem as target so mv is atomic) ------------------
tmp_dump=$(mktemp -- "$dump_dir/.sqlite-dump.XXXXXX.sql")
tmp_err=$(mktemp)
tmp_verify_dir=$(mktemp -d)
cleanup() { rm -f -- "$tmp_dump" "$tmp_err"; rm -rf -- "$tmp_verify_dir"; }
trap cleanup EXIT

# Common sqlite3 options: read-only, stop on first error, wait if locked.
sq() { sqlite3 -batch -bail -readonly -cmd '.timeout 30000' "$@"; }

# --- Integrity check ---------------------------------------------------------
log "checking integrity of '$DB'"
if ! integrity=$(sq "$DB" 'PRAGMA integrity_check;' 2>"$tmp_err"); then
    cat -- "$tmp_err" >&2 || true
    fail "integrity check could not run on '$DB'"
fi
[[ "$integrity" == "ok" ]] || fail "integrity check failed for '$DB': $integrity"

# Count tables and rows in the source, for later comparison.
count_query="SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
row_counts() {
    local db=$1 t q
    local -a tables
    mapfile -t tables < <(sqlite3 -batch -bail -readonly -cmd '.timeout 30000' "$db" "$count_query")
    for t in "${tables[@]}"; do
        q="SELECT count(*) FROM \"${t//\"/\"\"}\";"
        printf '%s\t%s\n' "$t" "$(sqlite3 -batch -bail -readonly -cmd '.timeout 30000' "$db" "$q")"
    done
}

# --- Dump --------------------------------------------------------------------
# .dump wraps everything in BEGIN TRANSACTION ... COMMIT, giving a consistent
# snapshot. sqlite3 may still exit 0 on some errors, so the output is checked.
log "dumping '$DB' to temporary file"
if ! sq "$DB" '.dump' >"$tmp_dump" 2>"$tmp_err"; then
    cat -- "$tmp_err" >&2 || true
    fail "sqlite3 .dump failed"
fi

if [[ -s "$tmp_err" ]]; then
    cat -- "$tmp_err" >&2
    fail "sqlite3 wrote errors to stderr during dump"
fi

[[ -s "$tmp_dump" ]] || fail "dump output is empty"

# Corruption during dump shows up as a trailing ROLLBACK instead of COMMIT.
if grep -q -- '^ROLLBACK; -- due to errors' "$tmp_dump"; then
    fail "dump ended with ROLLBACK (errors while reading the database)"
fi
last_line=$(tail -n 1 -- "$tmp_dump")
[[ "$last_line" == "COMMIT;" ]] || fail "dump is incomplete (last line is not COMMIT;)"

# Make sure the data actually reached the disk (catches ENOSPC / EIO late).
sync -- "$tmp_dump" || fail "could not flush dump to disk"

# --- Verify by restoring into a scratch database -----------------------------
log "verifying dump by restoring into a scratch database"
verify_db="$tmp_verify_dir/verify.db"
if ! sqlite3 -batch -bail "$verify_db" <"$tmp_dump" 2>"$tmp_err"; then
    cat -- "$tmp_err" >&2 || true
    fail "dump could not be restored into a scratch database"
fi
if [[ -s "$tmp_err" ]]; then
    cat -- "$tmp_err" >&2
    fail "errors while restoring dump into scratch database"
fi

src_counts=$(row_counts "$DB")
dst_counts=$(row_counts "$verify_db")
if [[ "$src_counts" != "$dst_counts" ]]; then
    log "source row counts:"; printf '%s\n' "$src_counts" >&2
    log "restored row counts:"; printf '%s\n' "$dst_counts" >&2
    fail "restored dump does not match source table/row counts"
fi

# --- Publish atomically ------------------------------------------------------
chmod 600 -- "$tmp_dump"
mv -f -- "$tmp_dump" "$DUMP_PATH" || fail "could not move dump into place at '$DUMP_PATH'"
sync -- "$dump_dir" 2>/dev/null || sync

[[ -s "$DUMP_PATH" ]] || fail "final dump '$DUMP_PATH' is missing or empty"

size=$(stat -c %s -- "$DUMP_PATH")
tables=$(printf '%s' "$src_counts" | grep -c . || true)
log "OK: wrote '$DUMP_PATH' ($size bytes, $tables tables, verified)"
exit 0
