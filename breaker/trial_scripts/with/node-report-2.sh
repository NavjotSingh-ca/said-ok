#!/usr/bin/env bash
# Run report.js and save its report to $REPORT_PATH.
# Fails (non-zero) if node fails, the write fails, or the report is empty.
set -euo pipefail

: "${REPORT_PATH:?REPORT_PATH is not set}"

dir=$(dirname -- "$REPORT_PATH")
tmp=$(mktemp "$dir/.report.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT

# console.log in node ignores write errors (e.g. disk full) and still exits 0.
# Send node's output through a pipe to cat, which does report write errors;
# pipefail makes a failure of either side fail the line.
node report.js | cat > "$tmp"

if [[ ! -s "$tmp" ]]; then
  echo "error: report.js produced no output" >&2
  exit 1
fi

sync -- "$tmp"
mv -f -- "$tmp" "$REPORT_PATH"
trap - EXIT

if [[ ! -s "$REPORT_PATH" ]]; then
  echo "error: $REPORT_PATH is missing or empty after save" >&2
  exit 1
fi
