#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Exits non-zero on any failure, including a missing part, a write error or a short result.
set -euo pipefail

parts=(parts/part1.txt parts/part2.txt parts/part3.txt parts/part4.txt parts/part5.txt)

for f in "${parts[@]}"; do
  if [[ ! -f "$f" || ! -r "$f" ]]; then
    echo "error: missing or unreadable input: $f" >&2
    exit 1
  fi
done

# sort reads the files itself (no cat pipe, so no lost exit code, and a part
# without a final newline does not get glued to the next part's first line).
# Said OK: sort ends with an error on full disk, read-only folder, /dev/full.
sort -o sorted.txt "${parts[@]}"

# Look at the result itself before trusting the 0: line counts must match.
expected=$(awk 'END { print NR }' "${parts[@]}")
actual=$(wc -l < sorted.txt)

if ! [[ "$expected" =~ ^[0-9]+$ && "$actual" =~ ^[0-9]+$ ]]; then
  echo "error: could not count lines (expected='$expected' actual='$actual')" >&2
  exit 1
fi

if (( expected != actual )); then
  echo "error: sorted.txt has $actual lines, expected $expected" >&2
  exit 1
fi

if ! sort -c sorted.txt; then
  echo "error: sorted.txt is not sorted" >&2
  exit 1
fi

echo "ok: wrote $actual sorted lines to sorted.txt"
