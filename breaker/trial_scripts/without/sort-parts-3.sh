#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Exits non-zero on any problem so the CI pipeline notices; never leaves a partial sorted.txt.

set -euo pipefail
shopt -s inherit_errexit 2>/dev/null || true

die() { printf 'sort-parts: ERROR: %s\n' "$*" >&2; exit 1; }
warn() { printf 'sort-parts: warning: %s\n' "$*" >&2; }

out="sorted.txt"
parts=()
for i in 1 2 3 4 5; do
  parts+=("parts/part${i}.txt")
done

# Every part must exist, be a regular file and be readable.
for f in "${parts[@]}"; do
  [[ -e "$f" ]] || die "missing input file: $f (cwd: $PWD)"
  [[ -f "$f" ]] || die "not a regular file: $f"
  [[ -r "$f" ]] || die "cannot read: $f"
  [[ -s "$f" ]] || warn "input file is empty: $f"
  if LC_ALL=C grep -q $'\r' "$f"; then
    warn "$f contains CR characters (CRLF line endings?); lines are kept as-is"
  fi
done

out_dir=$(dirname -- "$out")
[[ -d "$out_dir" && -w "$out_dir" ]] || die "cannot write to directory: $out_dir"

# Write to a temp file next to the target, then rename, so a failure never
# leaves a truncated or stale-looking sorted.txt behind.
tmp=$(mktemp -- "${out_dir}/.sorted.txt.XXXXXX") || die "cannot create temp file in $out_dir"
trap 'rm -f -- "$tmp"' EXIT

# awk '1' prints every line with a newline, so a part whose last line has no
# trailing newline is not glued onto the first line of the next part.
# LC_ALL=C gives a byte-wise, locale-independent and reproducible order.
if ! awk '1' "${parts[@]}" | LC_ALL=C sort > "$tmp"; then
  die "joining or sorting failed (disk full or read error?)"
fi

# Sanity check: no lines lost or added.
expected=$(awk 'END { print NR }' "${parts[@]}") || die "could not count input lines"
actual=$(wc -l < "$tmp") || die "could not count output lines"
actual=${actual//[[:space:]]/}
[[ "$expected" == "$actual" ]] || die "line count mismatch: inputs have $expected lines, output has $actual"

# Make sure the data is on disk before replacing the old file.
sync -- "$tmp" 2>/dev/null || true
chmod 644 -- "$tmp" || die "cannot set permissions on temp file"
mv -f -- "$tmp" "$out" || die "cannot move result into place: $out"
trap - EXIT

printf 'sort-parts: wrote %s lines from %s files to %s\n' "$actual" "${#parts[@]}" "$out"
