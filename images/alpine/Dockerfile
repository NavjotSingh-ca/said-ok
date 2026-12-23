# Alpine test image for Said OK. The base is pinned by digest.
# Alpine's basic tools (wget, gzip, tar, find, xargs, sort, cp) are BusyBox,
# so they are left as they are. Only tools BusyBox lacks are added.
FROM alpine@sha256:bc21487101ae47172509130ee1092cc273a831968d64b617776d1f69c81e42ab
RUN apk add --no-cache strace python3 bash curl jq nodejs git sqlite rsync zip unzip xz zstd bzip2
# Layer 2: languages, databases and other tools. GNU coreutils, findutils, tar,
# gzip and wget are NOT added, so the BusyBox versions are the ones tested.
RUN apk add --no-cache make gcc g++ musl-dev go rust cargo openjdk21-jdk ruby php83 perl \
      py3-pytest py3-psycopg2 py3-pymysql py3-redis npm postgresql postgresql-client mariadb mariadb-client redis \
      7zip lz4 pigz aria2 parallel moreutils miller gnupg openssl xxd file sudo \
      ffmpeg imagemagick pandoc-cli poppler-utils \
    && ln -sf /usr/bin/php83 /usr/bin/php
# Layer 3: JavaScript test runners, pinned.
RUN npm install -g jest@29.7.0 vitest@2.1.9 mocha@10.8.2
RUN adduser -D -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /sbin/apk\n' > /etc/sudoers.d/runner-apk \
    && chmod 0440 /etc/sudoers.d/runner-apk
USER runner
WORKDIR /home/runner
