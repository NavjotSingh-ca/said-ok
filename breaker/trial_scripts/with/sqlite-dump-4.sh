#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Exits non-zero on any failure, including the cases where sqlite3 itself
# would end with 0 (missing database, disk full while writing, corruption).
set -euo pipefail

DB="app.db"

fail() { echo "sqlite-dump: ERROR: $*" >&2; exit 1; }

[ -n "${DUMP_PATH:-}" ] || fail "DUMP_PATH is not set"
command -v sqlite3 >/dev/null 2>&1 || fail "sqlite3 not found"

# sqlite3 silently creates an empty database when the file is missing,
# so check that a real, readable, non-empty file is there first.
[ -f "$DB" ] || fail "database file '$DB' does not exist"
[ -r "$DB" ] || fail "database file '$DB' is not readable"
[ -s "$DB" ] || fail "database file '$DB' is empty"

dump_dir="$(dirname -- "$DUMP_PATH")"
[ -d "$dump_dir" ] || fail "output directory '$dump_dir' does not exist"

tmp="$(mktemp "${DUMP_PATH}.tmp.XXXXXX")" || fail "cannot create temp file next to '$DUMP_PATH'"
verify_dir="$(mktemp -d)" || fail "cannot create temp directory"
verify_db="$verify_dir/verify.db"
cleanup() { rm -f -- "$tmp"; rm -rf -- "$verify_dir"; }
trap cleanup EXIT

# 1. Make sure the source is a valid, uncorrupted SQLite database.
ic="$(sqlite3 -bail -readonly "$DB" "PRAGMA integrity_check;" 2>&1)" \
  || fail "cannot open '$DB' as an SQLite database: $ic"
[ "$ic" = "ok" ] || fail "integrity check of '$DB' failed: $ic"

# 2. Dump. Pipe through cat so that write errors (e.g. disk full), which
#    sqlite3 ignores, are reported and fail the pipeline via pipefail.
sqlite3 -bail -readonly "$DB" .dump | cat > "$tmp" \
  || fail "dump of '$DB' failed (write error or sqlite3 error)"

# 3. Sanity-check the dump text.
[ -s "$tmp" ] || fail "dump file is empty"
if grep -q -e 'CORRUPTION ERROR' -e '/\*\*\*\* ERROR' "$tmp"; then
  fail "dump contains error markers"
fi
[ "$(tail -n 1 "$tmp")" = "COMMIT;" ] || fail "dump is truncated (no final COMMIT;)"

# 4. Restore the dump into a scratch database and compare with the source.
sqlite3 -bail "$verify_db" < "$tmp" >/dev/null || fail "dump does not restore cleanly"
[ -s "$verify_db" ] || [ "$(sqlite3 -readonly "$DB" "SELECT count(*) FROM sqlite_schema;")" = "0" ] \
  || fail "restored database is empty"

schema_q="SELECT type, name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name;"
src_schema="$(sqlite3 -bail -readonly "$DB" "$schema_q")" || fail "cannot read source schema"
dst_schema="$(sqlite3 -bail -readonly "$verify_db" "$schema_q")" || fail "cannot read restored schema"
[ "$src_schema" = "$dst_schema" ] || fail "restored schema differs from source"

tables="$(sqlite3 -bail -readonly "$DB" \
  "SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")" \
  || fail "cannot list tables"
while IFS= read -r t; do
  [ -n "$t" ] || continue
  q="SELECT count(*) FROM \"${t//\"/\"\"}\";"
  a="$(sqlite3 -bail -readonly "$DB" "$q")" || fail "cannot count rows in source table '$t'"
  b="$(sqlite3 -bail -readonly "$verify_db" "$q")" || fail "cannot count rows in restored table '$t'"
  [ "$a" = "$b" ] || fail "row count mismatch in table '$t' (source $a, dump $b)"
done <<< "$tables"

# 5. Flush to disk and move into place atomically.
sync -- "$tmp" || fail "cannot flush dump to disk"
mv -f -- "$tmp" "$DUMP_PATH" || fail "cannot move dump to '$DUMP_PATH'"
sync -- "$dump_dir" 2>/dev/null || true

[ -s "$DUMP_PATH" ] || fail "final dump file '$DUMP_PATH' is missing or empty"
echo "sqlite-dump: wrote $(wc -c < "$DUMP_PATH") bytes to $DUMP_PATH"
