# Ubuntu test image for Said OK. The base is pinned by digest.
FROM ubuntu@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
# Layer 1: the base tools (stage 2).
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      strace python3 ca-certificates curl wget gzip bzip2 xz-utils zstd tar zip unzip \
      coreutils findutils sed gawk grep jq nodejs git rsync sqlite3 procps \
    && rm -rf /var/lib/apt/lists/*
# Layer 2: more tools for stage 3 (languages, databases, archives, media, test runners).
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      make gcc g++ libc6-dev golang-go rustc cargo default-jdk-headless ruby php-cli perl \
      python3-pip python3-venv python3-pytest npm \
      postgresql postgresql-client mariadb-server mariadb-client redis-server redis-tools \
      p7zip-full lz4 pigz aria2 parallel moreutils miller csvkit \
      gnupg openssl xxd bsdextrautils file sudo \
      ffmpeg imagemagick pandoc poppler-utils \
    && rm -rf /var/lib/apt/lists/*
RUN userdel -r ubuntu 2>/dev/null; useradd -m -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /usr/bin/apt-get\n' > /etc/sudoers.d/runner-apt \
    && chmod 0440 /etc/sudoers.d/runner-apt
USER runner
WORKDIR /home/runner
