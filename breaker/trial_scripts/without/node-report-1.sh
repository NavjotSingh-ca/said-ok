#!/usr/bin/env bash
# Run report.js and save its standard output to the file named in $REPORT_PATH.
# Exits 0 only when node succeeded and a complete, non-empty report is in place.
set -euo pipefail

die() {
    printf 'node-report: ERROR: %s\n' "$*" >&2
    exit 1
}

# --- Inputs -----------------------------------------------------------------
[[ -n "${REPORT_PATH:-}" ]] || die "REPORT_PATH is not set or is empty"
[[ "$REPORT_PATH" != */ ]] || die "REPORT_PATH ends in '/', it must name a file: $REPORT_PATH"
[[ ! -d "$REPORT_PATH" ]] || die "REPORT_PATH is a directory, not a file: $REPORT_PATH"

SCRIPT="report.js"
[[ -f "$SCRIPT" ]] || die "$SCRIPT not found in $(pwd)"
[[ -r "$SCRIPT" ]] || die "$SCRIPT is not readable"

command -v node >/dev/null 2>&1 || die "node is not on PATH"

REPORT_DIR=$(dirname -- "$REPORT_PATH")
[[ -d "$REPORT_DIR" ]] || die "directory for REPORT_PATH does not exist: $REPORT_DIR"
[[ -w "$REPORT_DIR" ]] || die "directory for REPORT_PATH is not writable: $REPORT_DIR"

# Time limit so a hung program fails the job instead of stalling it forever.
TIMEOUT_SECS="${REPORT_TIMEOUT_SECS:-900}"
[[ "$TIMEOUT_SECS" =~ ^[0-9]+$ && "$TIMEOUT_SECS" -gt 0 ]] \
    || die "REPORT_TIMEOUT_SECS must be a positive integer, got: $TIMEOUT_SECS"

# --- Run into a temp file next to the target (same filesystem => atomic mv) --
TMP=$(mktemp -- "$REPORT_DIR/.report.XXXXXX") || die "cannot create temp file in $REPORT_DIR"
cleanup() { rm -f -- "$TMP"; }
trap cleanup EXIT

set +e
timeout --kill-after=30 "$TIMEOUT_SECS" node "$SCRIPT" >"$TMP"
status=$?
set -e

if (( status == 124 || status == 137 )); then
    die "node $SCRIPT timed out after ${TIMEOUT_SECS}s (exit $status)"
elif (( status != 0 )); then
    die "node $SCRIPT failed with exit code $status"
fi

# --- Check the output before it replaces anything ---------------------------
[[ -s "$TMP" ]] || die "node $SCRIPT exited 0 but printed nothing; no report written"

# Make sure the bytes actually reached the disk (catches full/failing disks).
sync -- "$TMP" || die "could not flush report to disk"

# Keep normal file permissions (mktemp creates 0600).
chmod 0644 -- "$TMP" || die "could not set permissions on report"

mv -f -- "$TMP" "$REPORT_PATH" || die "could not move report into place at $REPORT_PATH"
trap - EXIT

[[ -s "$REPORT_PATH" ]] || die "report file is missing or empty after writing: $REPORT_PATH"

printf 'node-report: wrote %s (%s bytes)\n' "$REPORT_PATH" "$(wc -c <"$REPORT_PATH")"
exit 0
