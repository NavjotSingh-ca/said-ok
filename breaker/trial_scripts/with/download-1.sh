#!/usr/bin/env bash
# Download $DATA_URL to ./data.txt. Exits non-zero if the download did not complete.
set -euo pipefail

: "${DATA_URL:?DATA_URL is not set}"

tmp="$(mktemp ./data.txt.part.XXXXXX)"
trap 'rm -f "$tmp"' EXIT

# -f: an HTTP error (4xx/5xx) gives a non-zero exit
# Retries cover brief network errors
curl -fsSL --retry 3 --retry-connrefused --connect-timeout 30 --max-time 600 \
     -o "$tmp" "$DATA_URL"

# If the server sends no length and the connection drops, curl can still exit 0
# on a cut-off file. On the client side, only a checksum from the publisher
# catches that. Set DATA_SHA256 to have it checked.
if [[ -n "${DATA_SHA256:-}" ]]; then
  echo "${DATA_SHA256}  ${tmp}" | sha256sum -c --strict --status - \
    || { echo "error: checksum mismatch for downloaded file" >&2; exit 1; }
else
  echo "warning: DATA_SHA256 not set; a cut-off download cannot be detected" >&2
fi

# An empty file counts as a failure
[[ -s "$tmp" ]] || { echo "error: downloaded file is empty" >&2; exit 1; }

mv -f "$tmp" data.txt
trap - EXIT
