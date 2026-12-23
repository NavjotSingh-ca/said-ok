#!/usr/bin/env bash
# Run report.js and save its report to $REPORT_PATH.
# Exits non-zero if the report was not fully produced and saved.
set -euo pipefail

if [[ -z "${REPORT_PATH:-}" ]]; then
  echo "error: REPORT_PATH is not set" >&2
  exit 1
fi

dir=$(dirname -- "$REPORT_PATH")
tmp=$(mktemp "$dir/.report.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT

# console.log in node ignores write errors on a full disk and still exits 0.
# So node writes only into a pipe, and cat (which does report write errors)
# writes to disk. pipefail makes a node failure count too.
node report.js | cat > "$tmp"

# Flush to disk so delayed write errors (quota, network filesystems) show up here.
sync -- "$tmp"

if [[ ! -s "$tmp" ]]; then
  echo "error: report.js produced no output" >&2
  exit 1
fi

mv -f -- "$tmp" "$REPORT_PATH"
trap - EXIT
