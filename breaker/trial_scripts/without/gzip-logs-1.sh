#!/usr/bin/env bash
# Compress every .log file directly inside logs/ with gzip, replacing each
# file with its .gz. Exits non-zero if anything was not compressed and verified.

set -euo pipefail
shopt -s nullglob

LOG_DIR="logs"

die() { echo "ERROR: $*" >&2; exit 1; }

command -v gzip >/dev/null 2>&1 || die "gzip not found in PATH"
[[ -e "$LOG_DIR" ]] || die "'$LOG_DIR' does not exist (cwd: $(pwd))"
[[ -d "$LOG_DIR" ]] || die "'$LOG_DIR' is not a directory"
[[ -r "$LOG_DIR" && -w "$LOG_DIR" && -x "$LOG_DIR" ]] \
  || die "'$LOG_DIR' needs read, write and search permission"

files=("$LOG_DIR"/*.log)

if (( ${#files[@]} == 0 )); then
  echo "No .log files in '$LOG_DIR'; nothing to do."
  exit 0
fi

ok=0
failed=0

fail() { echo "FAIL: $*" >&2; failed=$((failed + 1)); }

for f in "${files[@]}"; do
  gz="$f.gz"

  if [[ -L "$f" ]]; then fail "'$f' is a symlink; not compressing"; continue; fi
  if [[ ! -f "$f" ]]; then fail "'$f' is not a regular file"; continue; fi
  if [[ -e "$gz" || -L "$gz" ]]; then
    fail "'$gz' already exists; refusing to overwrite (left '$f' untouched)"
    continue
  fi

  # gzip writes the .gz and removes the original only after a successful write.
  # It also refuses (non-zero) on files with multiple hard links.
  if ! gzip -- "$f"; then
    fail "gzip failed on '$f'"
    continue
  fi

  # Verify the result: .gz present and intact, original gone.
  if [[ ! -f "$gz" ]]; then fail "'$gz' missing after gzip"; continue; fi
  if ! gzip -t -- "$gz"; then fail "'$gz' failed integrity test"; continue; fi
  if [[ -e "$f" ]]; then fail "'$f' still present after gzip"; continue; fi

  echo "compressed: $f -> $gz"
  ok=$((ok + 1))
done

echo "Done: $ok compressed, $failed failed, ${#files[@]} found."

if (( failed > 0 )); then
  exit 1
fi
exit 0
