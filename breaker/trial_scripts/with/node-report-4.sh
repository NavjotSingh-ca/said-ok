#!/usr/bin/env bash
# Run report.js and save its report to $REPORT_PATH.
# Exits non-zero unless the full report is safely on disk.
set -euo pipefail

die() { echo "node-report: $*" >&2; exit 1; }

[[ -n "${REPORT_PATH:-}" ]] || die "REPORT_PATH is not set"
command -v node >/dev/null || die "node not found"
[[ -f report.js ]] || die "report.js not found in $(pwd)"

dir=$(dirname -- "$REPORT_PATH")
[[ -d "$dir" ]] || die "directory $dir does not exist"

# Capture into memory first. report.js may use console.log, which ignores
# write errors (e.g. disk full) and still exits 0, so it must never write
# straight to the disk. A pipe into bash cannot fill up. The trailing "x"
# keeps trailing newlines and proves node finished with status 0.
out=$(node report.js && printf x) || die "report.js failed (exit $?)"
out=${out%x}
[[ -n "$out" ]] || die "report.js printed nothing"

tmp=$(mktemp "$dir/.report.XXXXXX") || die "cannot create temp file in $dir"
trap 'rm -f -- "$tmp"' EXIT

# bash's builtin printf reports write errors such as ENOSPC.
printf '%s' "$out" > "$tmp" || die "writing the report failed"
sync -- "$tmp" || die "sync failed"

expected=$(LC_ALL=C; printf '%s' "${#out}")
actual=$(stat -c %s -- "$tmp") || die "cannot stat $tmp"
[[ "$actual" == "$expected" ]] || die "size mismatch: wrote $actual of $expected bytes"

mv -f -- "$tmp" "$REPORT_PATH" || die "cannot move report into $REPORT_PATH"
trap - EXIT
echo "node-report: saved $actual bytes to $REPORT_PATH"
