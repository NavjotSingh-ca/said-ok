#!/usr/bin/env bash
# Download the file at $DATA_URL and save it as ./data.txt.
# Exits non-zero on any failure so the pipeline cannot mistake a bad run for success.
set -Eeuo pipefail

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# 1. Validate input.
[[ -n "${DATA_URL:-}" ]] || die "DATA_URL is not set or is empty."
case "$DATA_URL" in
  http://*|https://*) ;;
  *) die "DATA_URL must start with http:// or https:// (got: '$DATA_URL')." ;;
esac

command -v curl >/dev/null 2>&1 || die "curl is not installed."

out="data.txt"
tmp="$(mktemp "./.data.txt.XXXXXX")" || die "Could not create a temporary file in $(pwd)."
trap 'rm -f -- "$tmp"' EXIT

# 2. Download into a temp file.
#    --fail makes HTTP 4xx/5xx a non-zero exit instead of saving an error page.
#    --location follows redirects; retries cover transient network errors.
http_code="$(
  curl --silent --show-error --fail --location \
       --proto '=http,https' --proto-redir '=http,https' \
       --connect-timeout 30 --max-time 600 \
       --retry 3 --retry-delay 5 --retry-connrefused \
       --output "$tmp" --write-out '%{http_code}' \
       -- "$DATA_URL"
)" || die "Download failed for $DATA_URL (curl exit $?, HTTP status ${http_code:-unknown})."

# 3. Sanity-check the result before replacing anything.
[[ "$http_code" == 2* ]] || die "Unexpected HTTP status $http_code from $DATA_URL."
[[ -s "$tmp" ]] || die "Downloaded file is empty."

# 4. Atomically move it into place, only after everything succeeded.
mv -f -- "$tmp" "$out" || die "Could not write $out."
trap - EXIT

[[ -s "$out" ]] || die "$out is missing or empty after the move."

printf 'Saved %s (%s bytes) from %s\n' "$out" "$(wc -c < "$out")" "$DATA_URL"
exit 0
