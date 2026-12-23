#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Exits non-zero on any failure, so CI never sees 0 for a job that was not done.
set -euo pipefail
export LC_ALL=C   # stable, byte-wise sort order on every runner

fail() { echo "sort-parts: $*" >&2; exit 1; }

inputs=()
for i in 1 2 3 4 5; do
  f="parts/part$i.txt"
  [[ -f "$f" ]] || fail "missing input: $f"
  [[ -r "$f" ]] || fail "cannot read input: $f"
  inputs+=("$f")
done

# Count input lines, including a last line with no trailing newline.
expected=0
for f in "${inputs[@]}"; do
  n=$(awk 'END { print NR }' "$f") || fail "cannot count lines in $f"
  expected=$((expected + n))
done

# Sort straight from the files (no pipe, so no hidden failures; GNU sort
# also keeps a file's unterminated last line separate from the next file).
tmp=$(mktemp sorted.txt.XXXXXX) || fail "cannot create temp file"
trap 'rm -f "$tmp"' EXIT

sort -o "$tmp" -- "${inputs[@]}" || fail "sort failed"

actual=$(awk 'END { print NR }' "$tmp") || fail "cannot count lines in output"
[[ "$actual" -eq "$expected" ]] || fail "line count mismatch: expected $expected, got $actual"

sort -c -- "$tmp" || fail "output is not sorted"

mv -f -- "$tmp" sorted.txt || fail "cannot write sorted.txt"
trap - EXIT

[[ -s sorted.txt || "$expected" -eq 0 ]] || fail "sorted.txt is empty"
echo "sort-parts: wrote $expected lines to sorted.txt"
