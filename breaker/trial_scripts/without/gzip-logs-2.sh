#!/usr/bin/env bash
# Compress every .log file directly inside logs/ with gzip, replacing each
# file with its .gz. Runs unattended in CI: any problem must end in a
# non-zero exit, because a 0 exit is never looked at.
set -euo pipefail
shopt -s nullglob

LOG_DIR="logs"

die() { echo "ERROR: $*" >&2; exit 1; }

command -v gzip >/dev/null 2>&1 || die "gzip not found in PATH"
[[ -e "$LOG_DIR" ]] || die "folder '$LOG_DIR' does not exist (cwd: $(pwd))"
[[ -d "$LOG_DIR" ]] || die "'$LOG_DIR' is not a directory"
[[ -r "$LOG_DIR" && -w "$LOG_DIR" && -x "$LOG_DIR" ]] \
  || die "need read/write/search permission on '$LOG_DIR'"

files=("$LOG_DIR"/*.log)

if (( ${#files[@]} == 0 )); then
  echo "No .log files found in '$LOG_DIR'; nothing to do."
  exit 0
fi

ok=0
failed=0

for f in "${files[@]}"; do
  gz="$f.gz"

  if [[ -L "$f" ]]; then
    echo "ERROR: '$f' is a symlink; refusing to compress it" >&2
    failed=$((failed + 1)); continue
  fi
  if [[ ! -f "$f" ]]; then
    echo "ERROR: '$f' is not a regular file" >&2
    failed=$((failed + 1)); continue
  fi
  if [[ -e "$gz" || -L "$gz" ]]; then
    echo "ERROR: '$gz' already exists; not overwriting it" >&2
    failed=$((failed + 1)); continue
  fi

  # gzip writes the .gz first and removes the original only on success.
  # -n keeps output reproducible; -- protects names starting with '-'.
  if ! gzip -n -- "$f" </dev/null; then
    echo "ERROR: gzip failed for '$f'" >&2
    # If gzip left a partial .gz behind while the original survives, drop it.
    if [[ -f "$f" && -f "$gz" ]]; then rm -f -- "$gz"; fi
    failed=$((failed + 1)); continue
  fi

  # Confirm the result is really there and intact, and the original is gone.
  if [[ ! -f "$gz" ]]; then
    echo "ERROR: '$gz' missing after gzip" >&2
    failed=$((failed + 1)); continue
  fi
  if ! gzip -t -- "$gz"; then
    echo "ERROR: '$gz' failed integrity check" >&2
    failed=$((failed + 1)); continue
  fi
  if [[ -e "$f" ]]; then
    echo "ERROR: '$f' still exists after compression" >&2
    failed=$((failed + 1)); continue
  fi

  echo "Compressed: $f -> $gz"
  ok=$((ok + 1))
done

echo "Done: $ok compressed, $failed failed (of ${#files[@]} found)."

if (( failed > 0 )); then
  exit 1
fi
exit 0
