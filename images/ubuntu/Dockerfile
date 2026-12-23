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
      python3-pip python3-venv python3-pytest python3-psycopg2 python3-pymysql python3-redis npm \
      postgresql postgresql-client mariadb-server mariadb-client redis-server redis-tools \
      p7zip-full lz4 pigz aria2 parallel moreutils miller csvkit \
      gnupg openssl xxd bsdextrautils file sudo \
      ffmpeg imagemagick pandoc poppler-utils \
    && rm -rf /var/lib/apt/lists/*
# Layer 2b: stage 6 (more shells, data and media tools, linters, more languages).
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      cpio shellcheck ripgrep fd-find gettext-base libxml2-utils xsltproc datamash \
      zsh ksh fish busybox openssh-client qpdf ghostscript libimage-exiftool-perl sox webp \
      librsvg2-bin optipng pngquant black flake8 pylint mypy python3-zstandard python3-lz4 \
      lua5.4 tcl ocaml-nox erlang-nox elixir mono-mcs r-base-core \
    && rm -rf /var/lib/apt/lists/*
# Layer 2c: stage 6, more languages and media tools.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      gfortran fp-compiler guile-3.0 sbcl swi-prolog-nox gnat ghc nim \
      bat qpdf graphicsmagick \
    && rm -rf /var/lib/apt/lists/*
# Layer 2d: stage 10, document tools from the plan's media family, and yq.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      tesseract-ocr libreoffice-writer-nogui yq nginx openssh-server \
    && rm -rf /var/lib/apt/lists/*
# Layer 3: JavaScript test runners, pinned. BUILD_PROXY and proxy-ca.crt are only for
# build machines that reach the npm registry through a proxy; elsewhere they are empty.
ARG BUILD_PROXY=""
COPY proxy-ca.crt* /tmp/
RUN if [ -n "$BUILD_PROXY" ]; then npm config set -g proxy "$BUILD_PROXY" && npm config set -g https-proxy "$BUILD_PROXY" && npm config set -g cafile /tmp/proxy-ca.crt; fi \
    && npm install -g jest@29.7.0 vitest@2.1.9 mocha@10.8.2 \
    && npm install -g typescript@5.7.2 eslint@9.17.0 prettier@3.4.2 esbuild@0.24.2 yarn@1.22.22 pnpm@9.15.1 \
    && (npm install -g bun@1.5.0 || echo "NOT AVAILABLE: bun") && (npm install -g deno@2.9.10 || echo "NOT AVAILABLE: deno") \
    && npm config delete -g proxy && npm config delete -g https-proxy && npm config delete -g cafile \
    && if [ -n "$BUILD_PROXY" ]; then export HTTPS_PROXY="$BUILD_PROXY" PIP_CERT=/tmp/proxy-ca.crt; fi \
    && pip install --break-system-packages --no-cache-dir uv==0.5.11 ruff==0.8.4 \
    && rm -f /tmp/proxy-ca.crt
RUN userdel -r ubuntu 2>/dev/null; useradd -m -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /usr/bin/apt-get\n' > /etc/sudoers.d/runner-apt \
    && chmod 0440 /etc/sudoers.d/runner-apt
# apt's only source is the test mirror on 127.0.0.1:18080 that the tests start themselves.
RUN rm -f /etc/apt/sources.list.d/ubuntu.sources /etc/apt/sources.list \
    && rm -f /etc/apt/apt.conf.d/docker-gzip-indexes \
    && printf 'deb [trusted=yes] http://127.0.0.1:18080/repo ./\n' > /etc/apt/sources.list.d/saidok.list
USER runner
WORKDIR /home/runner
