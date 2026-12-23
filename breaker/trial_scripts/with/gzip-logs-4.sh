#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
# Exits non-zero if any file was not compressed and verified.
set -euo pipefail
shopt -s nullglob

dir="logs"

if [[ ! -d "$dir" ]]; then
  echo "error: folder '$dir' not found" >&2
  exit 1
fi

files=("$dir"/*.log)

if (( ${#files[@]} == 0 )); then
  echo "no .log files in '$dir'; nothing to do"
  exit 0
fi

failed=0
for f in "${files[@]}"; do
  if ! gzip -- "$f"; then
    echo "error: gzip failed for '$f'" >&2
    failed=1
    continue
  fi
  if [[ -e "$f" ]]; then
    echo "error: '$f' still exists after gzip" >&2
    failed=1
    continue
  fi
  if [[ ! -s "$f.gz" ]]; then
    echo "error: '$f.gz' missing or empty" >&2
    failed=1
    continue
  fi
  if ! gzip -t -- "$f.gz"; then
    echo "error: '$f.gz' failed integrity test" >&2
    failed=1
    continue
  fi
  echo "compressed: $f -> $f.gz"
done

# Final check: no .log files may remain.
remaining=("$dir"/*.log)
if (( ${#remaining[@]} > 0 )); then
  echo "error: ${#remaining[@]} .log file(s) remain in '$dir':" >&2
  printf '  %s\n' "${remaining[@]}" >&2
  failed=1
fi

if (( failed )); then
  exit 1
fi

echo "done: ${#files[@]} file(s) compressed"
