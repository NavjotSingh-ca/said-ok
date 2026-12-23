# Debian test image for Said OK. The base is pinned by digest.
FROM debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      strace python3 ca-certificates curl wget gzip bzip2 xz-utils zstd tar zip unzip \
      coreutils findutils sed gawk grep jq nodejs git rsync sqlite3 procps \
    && rm -rf /var/lib/apt/lists/*
# Layer 2: more tools for stage 3 (languages, databases, archives, media, test runners).
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      make gcc g++ libc6-dev golang-go rustc cargo default-jdk-headless ruby php-cli perl \
      python3-pip python3-venv python3-pytest python3-psycopg2 python3-pymysql python3-redis npm \
      postgresql postgresql-client mariadb-server mariadb-client redis-server redis-tools \
      p7zip-full lz4 pigz aria2 parallel moreutils miller csvkit \
      gnupg openssl xxd bsdextrautils file sudo \
      ffmpeg imagemagick pandoc poppler-utils \
    && rm -rf /var/lib/apt/lists/*
# Layer 3: JavaScript test runners, pinned.
RUN npm install -g jest@29.7.0 vitest@2.1.9 mocha@10.8.2
RUN useradd -m -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /usr/bin/apt-get\n' > /etc/sudoers.d/runner-apt \
    && chmod 0440 /etc/sudoers.d/runner-apt
# apt's only source is the test mirror on 127.0.0.1:18080 that the tests start themselves.
RUN rm -f /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list \
    && rm -f /etc/apt/apt.conf.d/docker-gzip-indexes \
    && printf 'deb [trusted=yes] http://127.0.0.1:18080/repo ./\n' > /etc/apt/sources.list.d/saidok.list
USER runner
WORKDIR /home/runner
