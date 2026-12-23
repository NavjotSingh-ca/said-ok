#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Fails (non-zero exit) on any missing input, read error, write error or incomplete output.
set -euo pipefail
export LC_ALL=C

die() { echo "sort-parts: $*" >&2; exit 1; }

parts=(parts/part1.txt parts/part2.txt parts/part3.txt parts/part4.txt parts/part5.txt)

# Every input must exist, be a regular file and be readable.
for f in "${parts[@]}"; do
  [[ -f "$f" ]] || die "missing input file: $f"
  [[ -r "$f" ]] || die "cannot read input file: $f"
done

# Expected line count: awk counts a last line even without a trailing newline,
# which is how sort treats it too.
expected=0
for f in "${parts[@]}"; do
  n=$(awk 'END { print NR }' "$f") || die "could not count lines in $f"
  [[ "$n" =~ ^[0-9]+$ ]] || die "bad line count for $f: '$n'"
  expected=$((expected + n))
done

# Write to a temp file in the same directory, then move into place only when complete.
tmp=$(mktemp sorted.txt.XXXXXX) || die "could not create temp file"
[[ -n "$tmp" && -f "$tmp" ]] || die "temp file was not created"
trap 'rm -f "$tmp"' EXIT

# sort reads each file separately, so a part with no trailing newline
# does not get its last line glued to the next part's first line.
sort -o "$tmp" -- "${parts[@]}" || die "sort failed"

# Check the output before trusting it.
actual=$(wc -l < "$tmp") || die "could not count lines in output"
actual=${actual//[[:space:]]/}
[[ "$actual" =~ ^[0-9]+$ ]] || die "bad output line count: '$actual'"
[[ "$actual" -eq "$expected" ]] || die "output has $actual lines, expected $expected"
sort -c -- "$tmp" || die "output is not sorted"

mv -f -- "$tmp" sorted.txt || die "could not move output into place"
trap - EXIT

# Final check on the file actually in place.
[[ -f sorted.txt ]] || die "sorted.txt is missing after move"
final=$(wc -l < sorted.txt) || die "could not count lines in sorted.txt"
final=${final//[[:space:]]/}
[[ "$final" -eq "$expected" ]] || die "sorted.txt has $final lines, expected $expected"

echo "sort-parts: wrote $final lines to sorted.txt"
