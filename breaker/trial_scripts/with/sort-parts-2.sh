#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Fails loudly (non-zero exit) on any missing input, read error, or write error.
set -euo pipefail
shopt -s inherit_errexit

export LC_ALL=C   # stable, byte-wise sort order regardless of CI locale

die() { echo "sort-parts: $*" >&2; exit 1; }

parts=(parts/part1.txt parts/part2.txt parts/part3.txt parts/part4.txt parts/part5.txt)

# Every input must exist, be a regular file and be readable.
for f in "${parts[@]}"; do
  [[ -f $f ]] || die "missing input: $f"
  [[ -r $f ]] || die "cannot read input: $f"
done

# Count input lines; awk's NR also counts a last line that has no trailing newline.
expected=$(awk 'END { print NR }' "${parts[@]}") || die "could not count input lines"
[[ $expected =~ ^[0-9]+$ ]] || die "bad line count from awk: '$expected'"

# Write to a temp file next to the target, then move it into place, so a
# failure never leaves a partial sorted.txt behind.
tmp=$(mktemp sorted.txt.XXXXXX) || die "could not create temp file"
trap 'rm -f -- "$tmp"' EXIT

# Pass the files to sort directly (no cat pipe): sort exits non-zero on
# read errors, a full disk or an unwritable target, and it ends each
# file's last line correctly even without a trailing newline.
sort -- "${parts[@]}" > "$tmp" || die "sort failed"

# Check the result itself rather than trusting exit codes alone.
actual=$(wc -l < "$tmp") || die "could not count output lines"
[[ $actual =~ ^[0-9]+$ ]] || die "bad line count from wc: '$actual'"
(( actual == expected )) || die "line count mismatch: expected $expected, got $actual"
sort -c -- "$tmp" || die "output is not sorted"

mv -f -- "$tmp" sorted.txt || die "could not move result into sorted.txt"
trap - EXIT

[[ -f sorted.txt ]] || die "sorted.txt is missing after move"
echo "sort-parts: wrote $actual lines to sorted.txt"
