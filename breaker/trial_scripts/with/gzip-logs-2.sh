#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
# Exits non-zero unless every file was compressed, verified, and its original removed.
set -euo pipefail
shopt -s nullglob

dir="logs"

if [[ ! -d "$dir" ]]; then
  echo "error: folder '$dir' not found (cwd: $PWD)" >&2
  exit 1
fi

files=("$dir"/*.log)

if (( ${#files[@]} == 0 )); then
  echo "no .log files in $dir; nothing to do"
  exit 0
fi

# gzip exits 1 on error and 2 on warning (e.g. skipped symlink or hard-linked file);
# both are treated as failure.
if ! gzip -- "${files[@]}"; then
  echo "error: gzip reported a problem" >&2
  exit 1
fi

failed=0
for f in "${files[@]}"; do
  if [[ -e "$f" || -L "$f" ]]; then
    echo "error: original still present: $f" >&2
    failed=1
  fi
  if [[ ! -s "$f.gz" ]]; then
    echo "error: missing or empty archive: $f.gz" >&2
    failed=1
  elif ! gzip -t -- "$f.gz"; then
    echo "error: archive failed integrity test: $f.gz" >&2
    failed=1
  fi
done

if (( failed )); then
  exit 1
fi

echo "compressed ${#files[@]} file(s) in $dir"
