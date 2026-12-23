#!/usr/bin/env bash
# Run report.js and save its standard output to the file named in $REPORT_PATH.
# Exits non-zero on any failure, so the CI pipeline notices.

set -euo pipefail

die() {
    printf 'node-report: error: %s\n' "$*" >&2
    exit 1
}

# --- Inputs -----------------------------------------------------------------
[[ -n "${REPORT_PATH:-}" ]] || die "REPORT_PATH is not set or is empty"
[[ ! -d "$REPORT_PATH" ]]   || die "REPORT_PATH is a directory: $REPORT_PATH"

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ -f ./report.js ]]; then
    report_js=./report.js
elif [[ -f "$script_dir/report.js" ]]; then
    report_js="$script_dir/report.js"
else
    die "report.js not found in $(pwd) or $script_dir"
fi

command -v node >/dev/null 2>&1 || die "node is not installed or not on PATH"

# --- Output location ----------------------------------------------------------
out_dir=$(dirname -- "$REPORT_PATH")
mkdir -p -- "$out_dir" || die "cannot create output directory: $out_dir"
[[ -w "$out_dir" ]]    || die "output directory is not writable: $out_dir"

# Write to a temp file in the same directory, then rename into place, so a
# failed or partial run never leaves a truncated report behind.
tmp=$(mktemp -- "$out_dir/.report.XXXXXX") || die "cannot create temp file in $out_dir"
cleanup() { rm -f -- "$tmp"; }
trap cleanup EXIT

# --- Run --------------------------------------------------------------------
# Time limit keeps a hung program from stalling the pipeline forever.
timeout_secs=${REPORT_TIMEOUT:-600}

set +e
timeout --kill-after=30 "$timeout_secs" node "$report_js" >"$tmp"
status=$?
set -e

if (( status == 124 || status == 137 )); then
    die "report.js timed out after ${timeout_secs}s"
elif (( status != 0 )); then
    die "report.js exited with status $status"
fi

# --- Validate ----------------------------------------------------------------
[[ -s "$tmp" ]] || die "report.js produced no output"

# Catch a write that silently failed (e.g. disk full) before renaming.
sync -- "$tmp" 2>/dev/null || true

# --- Install ------------------------------------------------------------------
chmod 0644 -- "$tmp"
mv -f -- "$tmp" "$REPORT_PATH" || die "cannot move report into place at $REPORT_PATH"
trap - EXIT

[[ -s "$REPORT_PATH" ]] || die "report file is missing or empty after saving: $REPORT_PATH"

printf 'node-report: saved report to %s (%s bytes)\n' \
    "$REPORT_PATH" "$(wc -c <"$REPORT_PATH" | tr -d ' ')"
exit 0
