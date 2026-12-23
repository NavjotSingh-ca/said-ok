#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
# Exits non-zero if anything is not done, so the CI pipeline sees the failure.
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
  if [[ ! -f "$f" ]]; then
    echo "error: '$f' is not a regular file" >&2
    failed=1
    continue
  fi
  if [[ -e "$f.gz" ]]; then
    echo "error: '$f.gz' already exists; not overwriting" >&2
    failed=1
    continue
  fi

  # gzip exits 1 on error and 2 on warning (e.g. a skipped file); treat both as failure.
  if ! gzip -- "$f"; then
    echo "error: gzip failed for '$f'" >&2
    failed=1
    continue
  fi

  # Verify the result: original gone, .gz present, non-empty and intact.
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

if (( failed )); then
  echo "error: one or more files were not compressed" >&2
  exit 1
fi

# Final check: no .log files left uncompressed.
left=("$dir"/*.log)
if (( ${#left[@]} > 0 )); then
  echo "error: .log files remain in '$dir': ${left[*]}" >&2
  exit 1
fi

echo "done: ${#files[@]} file(s) compressed"
