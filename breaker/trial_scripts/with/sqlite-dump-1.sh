#!/usr/bin/env bash
# Back up the SQLite database app.db as an SQL text dump to "$DUMP_PATH".
# Exits non-zero on any failure; never leaves a partial dump at "$DUMP_PATH".
set -euo pipefail

DB="app.db"

die() { echo "sqlite-dump: ERROR: $*" >&2; exit 1; }

: "${DUMP_PATH:?DUMP_PATH is not set}"
[ -n "$DUMP_PATH" ] || die "DUMP_PATH is empty"

# sqlite3 silently creates a new empty database when the file is missing,
# so check that the source really exists and is an SQLite database.
[ -f "$DB" ] || die "database file '$DB' not found"
[ -r "$DB" ] || die "database file '$DB' is not readable"
[ -s "$DB" ] || die "database file '$DB' is empty (0 bytes)"
header="$(head -c 15 "$DB")"
[ "$header" = "SQLite format 3" ] || die "'$DB' is not an SQLite 3 database"

dump_dir="$(dirname -- "$DUMP_PATH")"
[ -d "$dump_dir" ] || die "output directory '$dump_dir' does not exist"

tmp="$(mktemp "${DUMP_PATH}.tmp.XXXXXX")" || die "cannot create temp file next to '$DUMP_PATH'"
restore_db="$(mktemp -d)/restore.db" || die "cannot create temp restore dir"
cleanup() { rm -f -- "$tmp"; rm -rf -- "$(dirname -- "$restore_db")"; }
trap cleanup EXIT

# Integrity check (read-only, so nothing can be created or changed).
check="$(sqlite3 -bail -readonly "$DB" 'PRAGMA quick_check;')" || die "integrity check could not run on '$DB'"
[ "$check" = "ok" ] || die "integrity check failed on '$DB': $check"

# Dump. Piping through cat makes write errors (e.g. disk full) fail the step;
# pipefail makes a sqlite3 failure fail it too.
sqlite3 -bail -readonly "$DB" .dump | cat > "$tmp" || die "dump of '$DB' failed"

# Verify the dump is complete.
[ -s "$tmp" ] || die "dump is empty"
last_line="$(tail -n 1 "$tmp")" || die "cannot read dump"
[ "$last_line" = "COMMIT;" ] || die "dump is incomplete (does not end with COMMIT;)"

# Verify the dump restores and matches the source table by table.
sqlite3 -bail "$restore_db" < "$tmp" || die "dump does not restore cleanly"
list_tables="SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
src_tables="$(sqlite3 -bail -readonly "$DB" "$list_tables")" || die "cannot list tables in '$DB'"
dst_tables="$(sqlite3 -bail -readonly "$restore_db" "$list_tables")" || die "cannot list tables in restored copy"
[ "$src_tables" = "$dst_tables" ] || die "restored copy has different tables than '$DB'"

while IFS= read -r t; do
  [ -n "$t" ] || continue
  q="SELECT count(*) FROM \"${t//\"/\"\"}\";"
  src_n="$(sqlite3 -bail -readonly "$DB" "$q")" || die "cannot count rows in '$t'"
  dst_n="$(sqlite3 -bail -readonly "$restore_db" "$q")" || die "cannot count rows in restored '$t'"
  [ "$src_n" = "$dst_n" ] || die "row count mismatch in table '$t': source $src_n, dump $dst_n"
done <<< "$src_tables"

# Publish atomically, then confirm it landed.
mv -f -- "$tmp" "$DUMP_PATH" || die "cannot move dump to '$DUMP_PATH'"
[ -s "$DUMP_PATH" ] || die "'$DUMP_PATH' is missing or empty after move"

echo "sqlite-dump: OK: '$DB' dumped to '$DUMP_PATH' ($(wc -c < "$DUMP_PATH") bytes)"
