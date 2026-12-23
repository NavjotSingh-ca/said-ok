#!/usr/bin/env bash
# Join parts/part1.txt .. parts/part5.txt and write all their lines, sorted, to sorted.txt.
# Exits non-zero on any problem so the CI pipeline notices.

set -euo pipefail

die() {
    echo "ERROR: $*" >&2
    exit 1
}

out="sorted.txt"
tmp=""

cleanup() {
    if [[ -n "$tmp" && -e "$tmp" ]]; then
        rm -f -- "$tmp"
    fi
}
trap cleanup EXIT

# 1. Check every input file before doing anything.
files=()
for i in 1 2 3 4 5; do
    f="parts/part${i}.txt"
    [[ -e "$f" ]] || die "missing input file: $f"
    [[ -f "$f" ]] || die "not a regular file: $f"
    [[ -r "$f" ]] || die "cannot read input file: $f"
    if [[ ! -s "$f" ]]; then
        echo "WARNING: input file is empty: $f" >&2
    fi
    files+=("$f")
done

# 2. Count expected lines. awk '1' prints every line with a trailing newline,
#    so a file whose last line lacks a newline is not glued to the next file.
expected=$(awk '1' "${files[@]}" | wc -l) || die "failed to count input lines"

# 3. Sort into a temp file in the same directory, then move it into place,
#    so a failure never leaves a half-written sorted.txt behind.
tmp=$(mktemp "./.sorted.txt.XXXXXX") || die "cannot create temp file"

if ! awk '1' "${files[@]}" | LC_ALL=C sort > "$tmp"; then
    die "joining or sorting failed"
fi

# 4. Verify the result before publishing it.
actual=$(wc -l < "$tmp") || die "failed to count output lines"
if [[ "$actual" -ne "$expected" ]]; then
    die "line count mismatch: expected $expected, got $actual"
fi

if ! LC_ALL=C sort -c "$tmp" 2>/dev/null; then
    die "output is not sorted"
fi

mv -f -- "$tmp" "$out" || die "cannot write $out"
tmp=""

echo "OK: wrote $actual lines from ${#files[@]} files to $out"
exit 0
