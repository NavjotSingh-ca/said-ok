#!/usr/bin/env bash
# Run report.js and save its standard output to "$REPORT_PATH".
# Exits non-zero on any failure, so the CI pipeline notices.
set -euo pipefail

die() { printf 'node-report: ERROR: %s\n' "$*" >&2; exit 1; }

: "${REPORT_PATH:?REPORT_PATH is not set}"
[[ -n "$REPORT_PATH" ]] || die "REPORT_PATH is empty"
[[ ! -d "$REPORT_PATH" ]] || die "REPORT_PATH '$REPORT_PATH' is a directory"

REPORT_JS="${REPORT_JS:-report.js}"
TIMEOUT_SECS="${REPORT_TIMEOUT:-600}"

command -v node >/dev/null 2>&1 || die "node not found on PATH"
[[ -f "$REPORT_JS" && -r "$REPORT_JS" ]] || die "cannot read '$REPORT_JS'"

out_dir="$(dirname -- "$REPORT_PATH")"
mkdir -p -- "$out_dir" || die "cannot create directory '$out_dir'"
[[ -w "$out_dir" ]] || die "directory '$out_dir' is not writable"

# Write to a temp file in the same directory, then rename into place,
# so a failed run never leaves a partial or empty report behind.
tmp="$(mktemp -- "$out_dir/.report.XXXXXX")" || die "cannot create temp file in '$out_dir'"
cleanup() { rm -f -- "$tmp"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

set +e
timeout --kill-after=30 "$TIMEOUT_SECS" node -- "$REPORT_JS" >"$tmp"
status=$?
set -e

if (( status == 124 || status == 137 )); then
  die "report.js timed out after ${TIMEOUT_SECS}s (exit $status)"
elif (( status != 0 )); then
  die "report.js failed with exit code $status"
fi

[[ -s "$tmp" ]] || die "report.js exited 0 but printed nothing; refusing to save an empty report"

# Make sure the data actually reached the disk (catches ENOSPC etc.).
sync -- "$tmp" 2>/dev/null || sync

# mktemp creates the file 0600; give it normal permissions per umask.
chmod "$(printf '%o' $(( 0666 & ~$(umask) )))" -- "$tmp" || die "cannot set permissions on report"

mv -f -- "$tmp" "$REPORT_PATH" || die "cannot move report into '$REPORT_PATH'"
trap - EXIT

[[ -s "$REPORT_PATH" ]] || die "report file '$REPORT_PATH' is missing or empty after save"

printf 'node-report: saved %s bytes to %s\n' "$(wc -c <"$REPORT_PATH")" "$REPORT_PATH"
exit 0
