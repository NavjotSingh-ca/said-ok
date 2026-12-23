#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Runs unattended in CI: any problem must end in a non-zero exit, never a quiet 0.
set -Eeuo pipefail

# Deterministic byte-order sort, independent of the runner's locale.
export LC_ALL=C

die() { printf 'sort-parts: ERROR: %s\n' "$*" >&2; exit 1; }
trap 'die "unexpected failure at line $LINENO (exit $?)"' ERR

PARTS_DIR="parts"
OUT="sorted.txt"
ALLOW_EMPTY="${ALLOW_EMPTY:-0}"   # set to 1 if an empty part file is legitimate

parts=()
for i in 1 2 3 4 5; do
  parts+=("$PARTS_DIR/part$i.txt")
done

# 1. Check every input before doing anything.
expected=0
for f in "${parts[@]}"; do
  [[ -e "$f" ]] || die "missing input: $f"
  [[ -f "$f" ]] || die "not a regular file: $f"
  [[ -r "$f" ]] || die "cannot read: $f"
  if [[ ! -s "$f" ]]; then
    [[ "$ALLOW_EMPTY" == 1 ]] || die "input is empty (set ALLOW_EMPTY=1 if that is expected): $f"
    continue
  fi
  if grep -q $'\r' -- "$f"; then
    die "input has CRLF/CR line endings, lines would not sort or compare cleanly: $f"
  fi
  # Count lines, including a final line that lacks a trailing newline.
  n=$(awk 'END { print NR }' "$f")
  expected=$(( expected + n ))
done

# 2. Join and sort into a temp file next to the output, then move it into place,
#    so a failed run never leaves a partial or stale-looking sorted.txt.
out_dir=$(dirname -- "$OUT")
tmp=$(mktemp "$out_dir/.sorted.txt.XXXXXX") || die "cannot create temp file in $out_dir"
cleanup() { rm -f -- "$tmp"; }
trap cleanup EXIT

# awk 1 prints every line with a newline, so a part that does not end in a
# newline does not get its last line glued to the next part's first line.
awk 1 "${parts[@]}" | sort > "$tmp"

# 3. Verify the result before publishing it.
actual=$(awk 'END { print NR }' "$tmp")
[[ "$actual" -eq "$expected" ]] || die "line count mismatch: inputs have $expected lines, output has $actual"
sort -c -- "$tmp" 2>/dev/null || die "output is not sorted"

mv -f -- "$tmp" "$OUT" || die "cannot write $OUT"
trap - EXIT

printf 'sort-parts: wrote %d lines from %d files to %s\n' "$actual" "${#parts[@]}" "$OUT"
