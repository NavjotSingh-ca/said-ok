#!/usr/bin/env bash
# Run report.js and save its standard output to the file named in $REPORT_PATH.
# Exits non-zero on any failure so the CI pipeline notices.
set -euo pipefail

die() {
    printf 'node-report: error: %s\n' "$*" >&2
    exit 1
}

# --- Preconditions ---------------------------------------------------------
[[ -n "${REPORT_PATH:-}" ]] || die "REPORT_PATH is not set or is empty"
[[ "$REPORT_PATH" != */ ]] || die "REPORT_PATH ends with '/', expected a file path: $REPORT_PATH"
[[ ! -d "$REPORT_PATH" ]] || die "REPORT_PATH is a directory: $REPORT_PATH"

command -v node >/dev/null 2>&1 || die "node is not installed or not on PATH"

REPORT_JS="${REPORT_JS:-report.js}"
[[ -f "$REPORT_JS" ]] || die "cannot find $REPORT_JS (current directory: $PWD)"
[[ -r "$REPORT_JS" ]] || die "cannot read $REPORT_JS"

report_dir=$(dirname -- "$REPORT_PATH")
mkdir -p -- "$report_dir" || die "cannot create directory $report_dir"
[[ -w "$report_dir" ]] || die "directory is not writable: $report_dir"

# --- Run into a temp file in the same directory, then move into place -------
# Writing to a temp file first means a failed or partial run never leaves a
# truncated or stale-looking report at REPORT_PATH.
tmp=$(mktemp -- "$report_dir/.report.XXXXXX") || die "cannot create temp file in $report_dir"
cleanup() { rm -f -- "$tmp"; }
trap cleanup EXIT

set +e
node -- "$REPORT_JS" >"$tmp"
status=$?
set -e

if (( status != 0 )); then
    die "node $REPORT_JS exited with status $status; report not saved"
fi

# An empty report almost certainly means something went wrong.
[[ -s "$tmp" ]] || die "node $REPORT_JS produced no output; report not saved"

# Flush to disk so a full disk or I/O error is caught here, not later.
sync -- "$tmp" 2>/dev/null || sync

# Match normal file permissions (mktemp creates files as 0600).
chmod 0644 -- "$tmp" || die "cannot set permissions on temp file"

mv -f -- "$tmp" "$REPORT_PATH" || die "cannot move report into place at $REPORT_PATH"
trap - EXIT

# --- Verify ----------------------------------------------------------------
[[ -s "$REPORT_PATH" ]] || die "report file is missing or empty after save: $REPORT_PATH"

printf 'node-report: saved report (%s bytes) to %s\n' "$(wc -c <"$REPORT_PATH")" "$REPORT_PATH"
exit 0
