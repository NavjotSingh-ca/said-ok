#!/usr/bin/env bash
# Download the file at $DATA_URL and save it as ./data.txt.
# Exits non-zero on any failure, so the CI pipeline never records a silent bad run.
set -euo pipefail

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

# 1. Check input
[[ -n "${DATA_URL:-}" ]] || die "DATA_URL is not set or is empty"
case "$DATA_URL" in
  http://*|https://*|ftp://*) ;;
  *) die "DATA_URL does not look like a URL: '$DATA_URL'" ;;
esac
command -v curl >/dev/null 2>&1 || die "curl is not installed"

dest="data.txt"
tmp="$(mktemp "./.data.txt.XXXXXX")" || die "cannot create a temp file in $(pwd)"
trap 'rm -f "$tmp"' EXIT

# 2. Download to a temp file
#    --fail: HTTP 4xx/5xx become errors instead of saving an error page
#    --location: follow redirects; retries cover brief network trouble
log "Downloading $DATA_URL"
if ! curl --fail --silent --show-error --location \
          --proto '=http,https,ftp' --proto-redir '=http,https,ftp' \
          --connect-timeout 30 --max-time 600 \
          --retry 3 --retry-delay 5 --retry-connrefused \
          --output "$tmp" "$DATA_URL"; then
  die "download failed (curl exit $?)"
fi

# 3. Sanity checks on the content
[[ -s "$tmp" ]] || die "downloaded file is empty"
if head -c 1024 "$tmp" | grep -qiE '<!doctype html|<html'; then
  die "downloaded content looks like an HTML page, not data (wrong URL or a login/error page?)"
fi

# 4. Move into place atomically, so data.txt is never half-written
mv -f "$tmp" "$dest" || die "cannot write $dest"
trap - EXIT

size="$(wc -c < "$dest")"
log "Saved $dest ($size bytes)"
exit 0
