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
# Layer 2b: stage 6. One package at a time, so a package Alpine lacks only makes
# its cases "not applicable" (the build log says which).
RUN for p in cpio shellcheck ripgrep fd gettext libxml2-utils libxslt datamash zsh fish openssh-keygen \
      qpdf ghostscript exiftool sox libwebp-tools rsvg-convert optipng pngquant black py3-flake8 py3-pylint py3-mypy \
      py3-zstandard py3-lz4 py3-pip lua5.4 tcl ocaml erlang elixir R gfortran fpc guile sbcl swi-prolog gcc-gnat ghc nim \
      bat graphicsmagick tesseract-ocr tesseract-ocr-data-eng imagemagick font-dejavu libreoffice-writer yq-go nginx openssh-server; do apk add --no-cache "$p" || echo "NOT AVAILABLE: $p"; done
# Layer 3: JavaScript tools, pinned.
RUN npm install -g jest@29.7.0 vitest@2.1.9 mocha@10.8.2 \
    && npm install -g typescript@5.7.2 eslint@9.17.0 prettier@3.4.2 esbuild@0.24.2 yarn@1.22.22 pnpm@9.15.1 \
    && (npm install -g bun@1.5.0 || echo "NOT AVAILABLE: bun") && (npm install -g deno@2.9.10 || echo "NOT AVAILABLE: deno") \
    && (pip install --break-system-packages --no-cache-dir uv==0.5.11 ruff==0.8.4 || echo "NOT AVAILABLE: uv ruff")
RUN adduser -D -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /sbin/apk\n' > /etc/sudoers.d/runner-apk \
    && chmod 0440 /etc/sudoers.d/runner-apk
# apk's only source is the test mirror on 127.0.0.1:18080 that the tests start themselves. It signs
# its package list with a key made here, for this image only, and trusted by apk.
RUN mkdir -p /opt/saidok \
    && openssl genrsa -out /opt/saidok/apk-test.rsa 2048 2>/dev/null \
    && openssl rsa -in /opt/saidok/apk-test.rsa -pubout -out /etc/apk/keys/saidok-test.rsa.pub 2>/dev/null \
    && chmod 0644 /opt/saidok/apk-test.rsa \
    && printf 'http://127.0.0.1:18080/alpine/main\n' > /etc/apk/repositories
USER runner
WORKDIR /home/runner
