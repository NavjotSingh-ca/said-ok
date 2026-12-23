#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
# Exits 0 only if every .log file was compressed and verified.
set -euo pipefail
shopt -s nullglob

dir="logs"

if [[ ! -d "$dir" ]]; then
  echo "ERROR: directory '$dir' does not exist (cwd: $(pwd))" >&2
  exit 1
fi

files=("$dir"/*.log)

if (( ${#files[@]} == 0 )); then
  echo "No .log files found in '$dir'; nothing to do."
  exit 0
fi

failures=0
done_count=0

for f in "${files[@]}"; do
  if [[ -L "$f" || ! -f "$f" ]]; then
    echo "ERROR: '$f' is not a regular file; skipping" >&2
    failures=$((failures + 1))
    continue
  fi

  if [[ -e "$f.gz" ]]; then
    echo "ERROR: '$f.gz' already exists; refusing to overwrite" >&2
    failures=$((failures + 1))
    continue
  fi

  # gzip writes f.gz and removes f only after a successful write.
  # Any non-zero status (including 2 = warning) counts as failure.
  if ! gzip -- "$f"; then
    echo "ERROR: gzip failed for '$f'" >&2
    failures=$((failures + 1))
    continue
  fi

  # Verify the outcome rather than trusting the exit status alone.
  if [[ -e "$f" ]]; then
    echo "ERROR: '$f' still exists after gzip" >&2
    failures=$((failures + 1))
    continue
  fi
  if [[ ! -s "$f.gz" ]]; then
    echo "ERROR: '$f.gz' is missing or empty after gzip" >&2
    failures=$((failures + 1))
    continue
  fi
  if ! gzip -t -- "$f.gz"; then
    echo "ERROR: integrity check failed for '$f.gz'" >&2
    failures=$((failures + 1))
    continue
  fi

  done_count=$((done_count + 1))
done

echo "Compressed $done_count of ${#files[@]} .log file(s) in '$dir'."

if (( failures > 0 )); then
  echo "ERROR: $failures file(s) failed." >&2
  exit 1
fi

exit 0
