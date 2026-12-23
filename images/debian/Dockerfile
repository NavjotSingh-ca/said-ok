# Debian test image for Said OK. The base is pinned by digest.
FROM debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      strace python3 ca-certificates curl wget gzip bzip2 xz-utils zstd tar zip unzip \
      coreutils findutils sed gawk grep jq nodejs git rsync sqlite3 procps \
    && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 runner
USER runner
WORKDIR /home/runner
