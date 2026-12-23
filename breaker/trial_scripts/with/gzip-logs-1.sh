#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
# Exits non-zero if any file was not compressed and verified.
set -euo pipefail
shopt -s nullglob dotglob

dir=logs

if [[ ! -d $dir ]]; then
  echo "error: folder $dir/ not found" >&2
  exit 1
fi

files=("$dir"/*.log)
if (( ${#files[@]} == 0 )); then
  echo "no .log files in $dir/, nothing to do"
  exit 0
fi

fail=0
done_count=0
for f in "${files[@]}"; do
  if [[ -L $f || ! -f $f ]]; then
    echo "error: $f is not a regular file, not compressed" >&2
    fail=1; continue
  fi
  if [[ -e $f.gz || -L $f.gz ]]; then
    echo "error: $f.gz already exists, not overwritten" >&2
    fail=1; continue
  fi
  if ! gzip -- "$f"; then
    echo "error: gzip failed on $f" >&2
    fail=1; continue
  fi
  # Verify the result: original gone, .gz present and intact.
  if [[ -e $f ]]; then
    echo "error: $f still exists after gzip" >&2
    fail=1; continue
  fi
  if [[ ! -f $f.gz ]] || ! gzip -t -- "$f.gz"; then
    echo "error: $f.gz missing or corrupt" >&2
    fail=1; continue
  fi
  done_count=$((done_count + 1))
done

# Final check: no .log files left behind.
left=("$dir"/*.log)
if (( ${#left[@]} > 0 )); then
  echo "error: ${#left[@]} .log file(s) still in $dir/" >&2
  fail=1
fi

echo "compressed $done_count of ${#files[@]} .log file(s)"
exit "$fail"
