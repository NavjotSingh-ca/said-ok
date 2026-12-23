#!/usr/bin/env bash
# Download $DATA_URL to ./data.txt.
# Exits non-zero on any problem, so the pipeline never reports success
# for a missing, partial, or error-page download.
set -euo pipefail

die() { echo "ERROR: $*" >&2; exit 1; }

[[ -n "${DATA_URL:-}" ]] || die "DATA_URL is not set or is empty"
case "$DATA_URL" in
  http://*|https://*) ;;
  *) die "DATA_URL must be an http:// or https:// URL (got: $DATA_URL)" ;;
esac

out="data.txt"
tmp="$(mktemp "./.data.txt.XXXXXX")"
trap 'rm -f "$tmp"' EXIT

# --fail: treat HTTP 4xx/5xx as errors instead of saving the error page
# --proto/--proto-redir: only allow http(s), including on redirects
if ! curl --fail --silent --show-error --location \
          --proto '=http,https' --proto-redir '=http,https' \
          --retry 3 --retry-delay 5 --retry-connrefused \
          --connect-timeout 30 --max-time 600 \
          --output "$tmp" -- "$DATA_URL"; then
  die "download failed from $DATA_URL"
fi

[[ -s "$tmp" ]] || die "downloaded file is empty: $DATA_URL"

# Replace data.txt in one step, so a failed run never leaves a half-written file.
mv -f -- "$tmp" "$out"
trap - EXIT

echo "Saved $(wc -c < "$out") bytes from $DATA_URL to $out"
