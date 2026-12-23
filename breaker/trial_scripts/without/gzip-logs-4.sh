#!/usr/bin/env bash
# Compress every .log file in logs/ with gzip, replacing each file with its .gz.
#
# Runs unattended in CI: any problem must end in a non-zero exit code, because
# nobody reads the log when the script exits 0.
#
# Exit codes:
#   0  every .log file was compressed and verified (or there were none to do)
#   1  at least one file could not be compressed or verified
#   2  setup problem (logs/ missing, not a directory, gzip missing)

set -euo pipefail
shopt -s nullglob

LOG_DIR="logs"

err() { printf 'ERROR: %s\n' "$*" >&2; }
info() { printf '%s\n' "$*"; }

if ! command -v gzip >/dev/null 2>&1; then
    err "gzip not found in PATH"
    exit 2
fi

if [[ ! -e "$LOG_DIR" ]]; then
    err "directory '$LOG_DIR' does not exist (working directory: $PWD)"
    exit 2
fi

if [[ ! -d "$LOG_DIR" ]]; then
    err "'$LOG_DIR' exists but is not a directory"
    exit 2
fi

if [[ ! -r "$LOG_DIR" || ! -w "$LOG_DIR" || ! -x "$LOG_DIR" ]]; then
    err "directory '$LOG_DIR' needs read, write and search permission"
    exit 2
fi

files=( "$LOG_DIR"/*.log )

if (( ${#files[@]} == 0 )); then
    info "No .log files found in '$LOG_DIR'; nothing to do."
    exit 0
fi

failed=0
done_count=0

for f in "${files[@]}"; do
    gz="$f.gz"

    # Refuse anything that is not a plain regular file (symlinks, dirs, fifos).
    if [[ -L "$f" ]]; then
        err "'$f' is a symbolic link; not compressing it"
        failed=$((failed + 1))
        continue
    fi
    if [[ ! -f "$f" ]]; then
        err "'$f' is not a regular file; not compressing it"
        failed=$((failed + 1))
        continue
    fi

    # Never overwrite an existing archive: that could destroy older data.
    if [[ -e "$gz" || -L "$gz" ]]; then
        err "'$gz' already exists; refusing to overwrite it ('$f' left as is)"
        failed=$((failed + 1))
        continue
    fi

    orig_size=$(stat -c %s -- "$f")

    # gzip writes the .gz, then removes the original only on success.
    # -n keeps output reproducible; no -f so it never overwrites or follows links.
    if ! gzip -n -- "$f"; then
        err "gzip failed for '$f'"
        # gzip removes a partial .gz on failure, but make sure we do not leave
        # a broken archive next to the original.
        if [[ -e "$f" && -e "$gz" ]]; then
            rm -f -- "$gz" || err "could not remove partial '$gz'"
        fi
        failed=$((failed + 1))
        continue
    fi

    # Verify the result instead of trusting the exit code alone.
    if [[ ! -f "$gz" ]]; then
        err "'$gz' was not created for '$f'"
        failed=$((failed + 1))
        continue
    fi
    if [[ -e "$f" ]]; then
        err "'$f' still exists after compression"
        failed=$((failed + 1))
        continue
    fi
    if ! gzip -t -- "$gz"; then
        err "'$gz' failed the integrity test"
        failed=$((failed + 1))
        continue
    fi
    # Check that the uncompressed size matches the original byte count.
    restored_size=$(gzip -dc -- "$gz" | wc -c)
    if [[ "$restored_size" != "$orig_size" ]]; then
        err "'$gz' decompresses to $restored_size bytes, expected $orig_size"
        failed=$((failed + 1))
        continue
    fi

    info "Compressed '$f' -> '$gz' ($orig_size bytes)"
    done_count=$((done_count + 1))
done

info "Compressed $done_count of ${#files[@]} .log file(s) in '$LOG_DIR'."

if (( failed > 0 )); then
    err "$failed file(s) were not compressed successfully"
    exit 1
fi

exit 0
