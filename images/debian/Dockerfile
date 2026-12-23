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
# Layer 2b: stage 6. One package at a time, so a package this release lacks only
# makes its cases "not applicable" (the build log says which).
RUN apt-get update && for p in cpio shellcheck ripgrep fd-find gettext-base libxml2-utils xsltproc datamash \
      zsh ksh fish busybox openssh-client qpdf ghostscript libimage-exiftool-perl sox webp \
      librsvg2-bin optipng pngquant black flake8 pylint mypy python3-zstandard python3-lz4 \
      lua5.4 tcl ocaml-nox erlang-nox elixir mono-mcs r-base-core \
      gfortran fp-compiler guile-3.0 sbcl swi-prolog-nox gnat ghc nim bat graphicsmagick \
      tesseract-ocr libreoffice-writer-nogui yq nginx openssh-server; do \
      DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$p" || echo "NOT AVAILABLE: $p"; \
    done && rm -rf /var/lib/apt/lists/*
# Layer 3: JavaScript tools, pinned.
RUN npm install -g jest@29.7.0 vitest@2.1.9 mocha@10.8.2 \
    && npm install -g typescript@5.7.2 eslint@9.17.0 prettier@3.4.2 esbuild@0.24.2 yarn@1.22.22 pnpm@9.15.1 \
    && (npm install -g bun@1.5.0 || echo "NOT AVAILABLE: bun") && (npm install -g deno@2.9.10 || echo "NOT AVAILABLE: deno") \
    && pip install --break-system-packages --no-cache-dir uv==0.5.11 ruff==0.8.4
RUN useradd -m -u 1000 runner \
    && printf 'runner ALL=(root) NOPASSWD: /usr/bin/apt-get\n' > /etc/sudoers.d/runner-apt \
    && chmod 0440 /etc/sudoers.d/runner-apt
# apt's only source is the test mirror on 127.0.0.1:18080 that the tests start themselves.
RUN rm -f /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list \
    && rm -f /etc/apt/apt.conf.d/docker-gzip-indexes \
    && printf 'deb [trusted=yes] http://127.0.0.1:18080/repo ./\n' > /etc/apt/sources.list.d/saidok.list
USER runner
WORKDIR /home/runner
