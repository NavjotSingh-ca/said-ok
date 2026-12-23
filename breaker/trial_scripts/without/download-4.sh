#!/usr/bin/env bash
# Download the file at $DATA_URL and save it as ./data.txt.
# Exits non-zero on any failure so the pipeline cannot report a false success.
set -euo pipefail

out="data.txt"

if [[ -z "${DATA_URL:-}" ]]; then
  echo "error: DATA_URL is not set or is empty" >&2
  exit 1
fi

# Download into a temp file in the same folder first, so a failed or partial
# download never leaves a broken or stale-looking data.txt behind.
tmp="$(mktemp "./.${out}.XXXXXX")"
trap 'rm -f -- "$tmp"' EXIT

# --fail: treat HTTP 4xx/5xx as errors instead of saving the error page.
# --proto/--proto-redir: allow only http(s), including after redirects.
# The URL is not printed, because it may contain a token.
if ! curl --fail --silent --show-error --location \
     --proto '=http,https' --proto-redir '=http,https' \
     --retry 3 --retry-delay 2 --retry-connrefused \
     --connect-timeout 30 --max-time 600 \
     --output "$tmp" \
     --url "$DATA_URL"; then
  echo "error: download from DATA_URL failed" >&2
  exit 1
fi

# An empty body almost always means something went wrong upstream. Fail loudly,
# because nobody reads the log of a run that exits 0.
if [[ ! -s "$tmp" ]]; then
  echo "error: downloaded file is empty" >&2
  exit 1
fi

chmod 0644 -- "$tmp"
mv -f -- "$tmp" "$out"

echo "saved $(wc -c < "$out") bytes to $out"
