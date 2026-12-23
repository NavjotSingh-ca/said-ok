#!/usr/bin/env bash
# Run report.js and save its report in "$REPORT_PATH".
# Exits non-zero if the report could not be produced or saved in full.
set -euo pipefail

if [ -z "${REPORT_PATH:-}" ]; then
  echo "error: REPORT_PATH is not set" >&2
  exit 1
fi

out_dir="$(dirname -- "$REPORT_PATH")"
if [ ! -d "$out_dir" ]; then
  echo "error: folder for REPORT_PATH does not exist: $out_dir" >&2
  exit 1
fi

# Write to a temp file in the same folder, then move it into place,
# so a failed run never leaves a half-written report at REPORT_PATH.
tmp="$(mktemp "$out_dir/.report.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT

# node's console.log ignores write errors (e.g. a full disk) and still exits 0.
# So node writes only to a pipe, and cat does the file write: cat exits
# non-zero on a write error, and pipefail makes either failure fail this line.
if ! node report.js | cat > "$tmp"; then
  echo "error: report.js failed or the report could not be written" >&2
  exit 1
fi

if [ ! -s "$tmp" ]; then
  echo "error: report.js printed nothing" >&2
  exit 1
fi

mv -f -- "$tmp" "$REPORT_PATH"
trap - EXIT
echo "report saved to $REPORT_PATH"
