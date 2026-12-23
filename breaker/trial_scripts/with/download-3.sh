#!/usr/bin/env bash
# Download $DATA_URL to ./data.txt. Exits non-zero unless the download is known complete.
set -euo pipefail

: "${DATA_URL:?DATA_URL is not set}"

tmp="$(mktemp ./data.txt.part.XXXXXX)"
trap 'rm -f "$tmp"' EXIT

# No --compressed: size_download must count the same bytes as Content-Length.
meta="$(curl --fail --silent --show-error --location \
  --retry 3 --retry-all-errors --connect-timeout 30 --max-time 600 \
  --output "$tmp" \
  --write-out '%{http_code}|%{http_version}|%{size_download}|%header{content-length}|%header{transfer-encoding}' \
  "$DATA_URL")"

IFS='|' read -r code http_ver got clen tenc <<<"$meta"
clen="${clen//[[:space:]]/}"
tenc="${tenc,,}"

if [[ "$code" != "200" ]]; then
  echo "error: HTTP status $code (expected 200)" >&2
  exit 1
fi

if [[ ! -s "$tmp" ]]; then
  echo "error: downloaded file is empty" >&2
  exit 1
fi

actual="$(stat -c %s "$tmp")"
if [[ "$actual" != "$got" ]]; then
  echo "error: file on disk has $actual bytes, curl received $got" >&2
  exit 1
fi

if [[ -n "${DATA_SHA256:-}" ]]; then
  # The strongest check: a checksum supplied by the publisher.
  if ! printf '%s  %s\n' "${DATA_SHA256,,}" "$tmp" | sha256sum --check --status; then
    echo "error: SHA-256 does not match DATA_SHA256" >&2
    exit 1
  fi
elif [[ -n "$clen" ]]; then
  if [[ ! "$clen" =~ ^[0-9]+$ ]] || [[ "$got" != "$clen" ]]; then
    echo "error: got $got bytes, server announced Content-Length '$clen'" >&2
    exit 1
  fi
elif [[ "$tenc" == *chunked* ]]; then
  : # chunked: curl itself fails if the final chunk is missing
elif [[ "$http_ver" == 2* || "$http_ver" == 3* ]]; then
  : # HTTP/2 and HTTP/3 frame the end of the body; curl fails on a reset stream
else
  # HTTP/1.x with neither a length nor chunking: a dropped connection looks
  # like a complete download, so completeness cannot be proven.
  echo "error: server sent no Content-Length; cannot confirm the download is complete." >&2
  echo "       Set DATA_SHA256 to the publisher's checksum to verify it." >&2
  exit 1
fi

chmod 644 "$tmp"
mv -f "$tmp" data.txt
trap - EXIT
echo "saved data.txt ($got bytes)"
