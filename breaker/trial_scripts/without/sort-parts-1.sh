#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Runs unattended in CI: any problem must end in a non-zero exit, never a silent 0.

set -Eeuo pipefail
shopt -s inherit_errexit 2>/dev/null || true

# Fixed collation so the result does not depend on the runner's locale.
export LC_ALL=C

out="sorted.txt"
inputs=()
for i in 1 2 3 4 5; do
  inputs+=("parts/part${i}.txt")
done

die() {
  printf 'sort-parts: ERROR: %s\n' "$*" >&2
  exit 1
}

tmp=""
cleanup() {
  if [[ -n "$tmp" && -e "$tmp" ]]; then
    rm -f -- "$tmp"
  fi
}
trap cleanup EXIT
trap 'die "command failed at line $LINENO: $BASH_COMMAND"' ERR

# 1. Every input must exist, be a regular file and be readable.
for f in "${inputs[@]}"; do
  [[ -e "$f" ]] || die "input missing: $f"
  [[ -f "$f" ]] || die "input is not a regular file: $f"
  [[ -r "$f" ]] || die "input not readable: $f"
done

# 2. Count expected lines. awk counts a final line that lacks a trailing
#    newline too, which wc -l would miss.
expected=0
for f in "${inputs[@]}"; do
  n=$(awk 'END { print NR }' "$f") || die "could not read: $f"
  [[ "$n" =~ ^[0-9]+$ ]] || die "bad line count for $f: '$n'"
  expected=$(( expected + n ))
done

# 3. Write to a temp file next to the target, then move it into place,
#    so a failure never leaves a partial or stale-looking sorted.txt.
out_dir=$(dirname -- "$out")
tmp=$(mktemp -- "${out_dir}/.sorted.txt.XXXXXX") || die "cannot create temp file in $out_dir"

# awk '1' re-emits every line with a newline, so a file whose last line has
# no trailing newline does not get glued onto the next file's first line.
# Strip a trailing CR so CRLF files sort the same as LF files.
awk '{ sub(/\r$/, ""); print }' "${inputs[@]}" | sort -o "$tmp" \
  || die "joining or sorting failed"

# 4. Check the result before publishing it.
actual=$(awk 'END { print NR }' "$tmp") || die "could not read temp output"
[[ "$actual" -eq "$expected" ]] \
  || die "line count mismatch: expected $expected, got $actual"

sort -c -- "$tmp" 2>/dev/null || die "output is not sorted"

if [[ "$expected" -gt 0 && ! -s "$tmp" ]]; then
  die "output is empty but inputs had $expected lines"
fi

mv -f -- "$tmp" "$out" || die "could not move result into $out"
tmp=""

[[ -f "$out" ]] || die "$out missing after move"

printf 'sort-parts: wrote %d lines to %s\n' "$expected" "$out"
exit 0
