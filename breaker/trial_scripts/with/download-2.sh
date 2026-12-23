#!/usr/bin/env bash
# Download $DATA_URL to ./data.txt. Exits non-zero if the download did not happen.
set -euo pipefail

: "${DATA_URL:?DATA_URL is not set}"

# Download to a temp file in the same folder, so data.txt is only ever a finished download.
tmp="$(mktemp ./data.txt.XXXXXX)"
trap 'rm -f "$tmp"' EXIT

# -f: fail on HTTP errors (4xx/5xx) instead of saving the error page.
# curl also fails (exit 18) when the server sent a length or chunked encoding and the body came up short.
curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 20 --max-time 600 \
     -o "$tmp" "$DATA_URL"

# Said OK: when the server sends no length and the connection drops, curl still exits 0 and no client-side
# check can prove the file is whole. Catch at least the empty case. If the publisher gives a size or
# checksum, set EXPECTED_SHA256 and it is checked here.
if [ ! -s "$tmp" ]; then
  echo "ERROR: downloaded file is empty: $DATA_URL" >&2
  exit 1
fi

if [ -n "${EXPECTED_SHA256:-}" ]; then
  echo "${EXPECTED_SHA256}  ${tmp}" | sha256sum -c --status - || {
    echo "ERROR: checksum mismatch for $DATA_URL" >&2
    exit 1
  }
fi

mv -f "$tmp" data.txt
trap - EXIT

[ -s data.txt ] || { echo "ERROR: data.txt missing after move" >&2; exit 1; }
echo "Saved $(wc -c < data.txt) bytes to data.txt"
