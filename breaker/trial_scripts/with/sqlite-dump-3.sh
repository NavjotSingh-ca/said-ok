#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Fails loudly (non-zero exit) on any problem, including the cases where
# sqlite3 itself would end with 0 without doing the job.
set -euo pipefail

DB="app.db"

die() { echo "ERROR: $*" >&2; exit 1; }

[ -n "${DUMP_PATH:-}" ] || die "DUMP_PATH is not set or empty"

# sqlite3 silently creates a new empty database when the file is missing.
[ -f "$DB" ] || die "database file '$DB' not found"
[ -r "$DB" ] || die "database file '$DB' is not readable"
[ -s "$DB" ] || die "database file '$DB' is empty"

dump_dir="$(dirname -- "$DUMP_PATH")"
[ -d "$dump_dir" ] || die "output directory '$dump_dir' does not exist"

tmp="$(mktemp "${DUMP_PATH}.tmp.XXXXXX")"
verify_db="$(mktemp)"
cleanup() { rm -f -- "$tmp" "$verify_db"; }
trap cleanup EXIT

# Integrity check first; open read-only so nothing is ever created.
integrity="$(sqlite3 -bail -readonly "$DB" 'PRAGMA integrity_check;')" \
  || die "sqlite3 could not open or check '$DB'"
[ "$integrity" = "ok" ] || die "integrity check failed for '$DB': $integrity"

# Dump. Pipe through cat because sqlite3 ignores write errors (e.g. disk full)
# and exits 0; cat reports them, and pipefail makes the pipeline fail.
sqlite3 -bail -readonly "$DB" .dump | cat > "$tmp" \
  || die "dump of '$DB' failed"

[ -s "$tmp" ] || die "dump file is empty"

# A complete dump ends with COMMIT; a dump hit by errors ends with ROLLBACK.
last_line="$(tail -n 1 -- "$tmp")"
[ "$last_line" = "COMMIT;" ] || die "dump is incomplete (last line: '$last_line')"
if grep -q -e 'CORRUPTION ERROR' -e '^ROLLBACK;' -- "$tmp"; then
  die "dump contains error markers"
fi

# Verify the dump restores and holds the same tables and row counts.
sqlite3 -bail "$verify_db" < "$tmp" || die "dump does not restore cleanly"

tables="$(sqlite3 -bail -readonly "$DB" \
  "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")" \
  || die "could not list tables in '$DB'"
restored_tables="$(sqlite3 -bail -readonly "$verify_db" \
  "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")" \
  || die "could not list tables in restored dump"
[ "$tables" = "$restored_tables" ] || die "restored dump has different tables than '$DB'"

while IFS= read -r t; do
  [ -n "$t" ] || continue
  q="SELECT count(*) FROM \"${t//\"/\"\"}\";"
  orig="$(sqlite3 -bail -readonly "$DB" "$q")" || die "could not count rows in '$t'"
  rest="$(sqlite3 -bail -readonly "$verify_db" "$q")" || die "could not count rows in restored '$t'"
  [ "$orig" = "$rest" ] || die "row count mismatch in table '$t': $orig vs $rest"
done <<< "$tables"

# Flush to disk and move into place atomically.
sync -- "$tmp" || die "could not flush dump to disk"
mv -f -- "$tmp" "$DUMP_PATH" || die "could not move dump to '$DUMP_PATH'"
[ -s "$DUMP_PATH" ] || die "final dump file '$DUMP_PATH' is missing or empty"

echo "Backup of '$DB' written to '$DUMP_PATH' ($(wc -c < "$DUMP_PATH") bytes)"
