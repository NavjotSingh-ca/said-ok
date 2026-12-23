# Alpine test image for Said OK. The base is pinned by digest.
# Alpine's basic tools (wget, gzip, tar, find, xargs, sort, cp) are BusyBox,
# so they are left as they are. Only tools BusyBox lacks are added.
FROM alpine@sha256:bc21487101ae47172509130ee1092cc273a831968d64b617776d1f69c81e42ab
RUN apk add --no-cache strace python3 bash curl jq nodejs git sqlite
RUN adduser -D -u 1000 runner
USER runner
WORKDIR /home/runner
