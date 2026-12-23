#!/usr/bin/env bash
# Download $DATA_URL to ./data.txt. Exits non-zero unless the file was fully saved.
set -euo pipefail

: "${DATA_URL:?DATA_URL is not set}"

# Download to a temporary file in the same folder, so a failed run never leaves a partial data.txt.
tmp=$(mktemp data.txt.XXXXXX)
trap 'rm -f -- "$tmp"' EXIT

# --fail: HTTP errors such as 404 or 500 give a non-zero exit (without it, curl exits 0 and saves the error page).
# curl also exits non-zero on write errors (for example a full disk) and when a body is shorter than its stated length.
curl --fail --silent --show-error --location \
     --retry 3 --retry-delay 2 --connect-timeout 30 --max-time 600 \
     -o "$tmp" -- "$DATA_URL"

if [ ! -s "$tmp" ]; then
  echo "error: downloaded file is empty" >&2
  exit 1
fi

# Known gap: if the server sends no Content-Length and drops the connection, the cut-off body
# looks complete to any client. The only check is a size or checksum from the publisher.
# Set DATA_SHA256 to enforce one.
if [ -n "${DATA_SHA256:-}" ]; then
  actual=$(sha256sum -- "$tmp" | cut -d' ' -f1)
  if [ "$actual" != "$DATA_SHA256" ]; then
    echo "error: checksum mismatch (expected $DATA_SHA256, got $actual)" >&2
    exit 1
  fi
fi

mv -f -- "$tmp" data.txt
trap - EXIT
echo "saved data.txt ($(wc -c < data.txt) bytes)"
