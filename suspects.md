# Suspects

The commands Said OK will test, in the order we test them.

## How we chose and ordered them

There is no public, trustworthy count of how often each command is run by people or by AI agents. So the order below is a judgement, made with these signals, and we say so plainly:

1. **What AI coding agents run most.** Agents spend most of their shell time installing packages, running tests and builds, using git, downloading, and moving data through pipes. These come first.
2. **What breaks silently in scripts, backups and builds**, from the families named in the project plan and from the prior work in [PRIOR-ART.md](PRIOR-ART.md).
3. **How common the program is on a normal Linux system**: part of every base system (coreutils, findutils, bash, tar, gzip) or in the default developer images.

Tier 1 is tested first (about 100 commands), then tier 2, then tier 3. Inside a tier, the order is rough. A command is a program **and the way it is normally written**, so `curl -o` and `curl | sh` are different suspects. When we test a command, its line here gets the case ids.

Status: `tested` (results published), `next`, or blank (not yet).

## Tier 1: most used, test first

| # | Command as normally written | Family | Status |
| --- | --- | --- | --- |
| 1 | `cmd1 \| cmd2 > out` (a pipe, first step fails) | shell | tested: pipe-cat-gzip, pipe-cat-sort |
| 2 | `for f in *; do ...; done` | shell | tested: for-loop-gzip |
| 3 | `find ... -exec cmd {} \;` | shell | tested: find-exec-semicolon |
| 4 | `find ... \| xargs cmd` | shell | tested: xargs-gzip |
| 5 | `curl -o file URL` | downloads | tested: curl-o |
| 6 | `curl -sL URL \| tar -xz` | downloads | tested: curl-pipe-tar |
| 7 | `wget -O file URL` | downloads | tested: wget-O |
| 8 | `node script.js > out` (console.log) | languages | tested: node-console-log |
| 9 | `python3 script.py > out` (print) | languages | tested: python3-print |
| 10 | `gzip -c file > out` | archives | tested: gzip-c |
| 11 | `tar -czf out.tar.gz dir` | archives | tested: tar-czf |
| 12 | `cp src dst` | archives | tested: cp |
| 13 | `sort file -o out` | data | tested: sort-o |
| 14 | `jq . file > out` | data | tested: jq |
| 15 | `printf ... > out` (bash builtin) | shell | tested: bash-printf |
| 16 | `cmd1 && cmd2` | shell | |
| 17 | `cmd1; cmd2` | shell | |
| 18 | `x=$(cmd)` then use `$x` | shell | |
| 19 | `set -e` script with a failing command inside `if`, `&&` or `$( )` | shell | |
| 20 | `while read line; do ...; done < file` | shell | |
| 21 | `cmd \| tee file` | shell | |
| 22 | `cmd > file` where the redirect target is not writable | shell | |
| 23 | `make` (a recipe step fails in a loop or pipe) | shell | |
| 24 | `make -k` / `make -j` | shell | |
| 25 | `sh -c '...'` (dash) | shell | |
| 26 | `git clone URL` | downloads | |
| 27 | `git fetch` / `git pull` | downloads | |
| 28 | `git push` | downloads | |
| 29 | `git commit -m` | code tools | |
| 30 | `git apply patch` | code tools | |
| 31 | `git stash` | code tools | |
| 32 | `git checkout file` | code tools | |
| 33 | `rsync -a src dst` | downloads | |
| 34 | `scp file host:` (local sshd) | downloads | |
| 35 | `curl -O URL` | downloads | |
| 36 | `curl URL \| sh` | downloads | |
| 37 | `curl -fsSL URL \| bash` | downloads | |
| 38 | `wget -qO- URL \| tar -xz` | downloads | |
| 39 | `npm install` | packages | |
| 40 | `npm ci` | packages | |
| 41 | `npm run build` | packages | |
| 42 | `npm test` | code tools | |
| 43 | `npx some-tool` | packages | |
| 44 | `pnpm install` | packages | |
| 45 | `yarn install` | packages | |
| 46 | `pip install pkg` | packages | |
| 47 | `pip install -r requirements.txt` | packages | |
| 48 | `uv pip install` / `uv sync` | packages | |
| 49 | `poetry install` | packages | |
| 50 | `apt-get update` (a mirror is dead) | packages | |
| 51 | `apt-get install -y pkg` | packages | |
| 52 | `apk add pkg` | packages | |
| 53 | `cargo build` | packages | |
| 54 | `go build` / `go mod download` | packages | |
| 55 | `pytest` (no tests found) | code tools | |
| 56 | `python -m unittest` (no tests found) | code tools | |
| 57 | `jest` / `vitest` (no tests found) | code tools | |
| 58 | `node --test` (no tests found) | code tools | |
| 59 | `go test ./...` (no test files) | code tools | |
| 60 | `cargo test` (filter matches nothing) | code tools | |
| 61 | `eslint .` / `ruff check` (no files matched) | code tools | |
| 62 | `prettier --write` / `black` (disk full) | code tools | |
| 63 | `tsc` | code tools | |
| 64 | `mypy` | code tools | |
| 65 | `sqlite3 db < file.sql` (one bad statement) | databases | |
| 66 | `psql -f file.sql` (one bad statement in the middle) | databases | |
| 67 | `psql -c "..."` | databases | |
| 68 | `pg_dump db > dump.sql` (disk full) | databases | |
| 69 | `pg_dump db \| gzip > dump.gz` (dump dies) | databases | |
| 70 | `pg_restore` | databases | |
| 71 | `mysql db < file.sql` | databases | |
| 72 | `mysqldump db > dump.sql` | databases | |
| 73 | `mysqldump db \| gzip > dump.gz` | databases | |
| 74 | `redis-cli SET` / `redis-cli --pipe` | databases | |
| 75 | `docker build .` | containers | |
| 76 | `docker run -d image` (program dies at once) | containers | |
| 77 | `docker compose up -d` | containers | |
| 78 | `docker cp` | containers | |
| 79 | `docker exec` | containers | |
| 80 | `systemctl start` / `systemctl restart` | containers | |
| 81 | `nginx -t` | containers | |
| 82 | `crontab` line `cmd >> log 2>&1` | shell | |
| 83 | `unzip file.zip` | archives | |
| 84 | `zip -r out.zip dir` | archives | |
| 85 | `tar -xzf file.tar.gz` (archive cut short) | archives | |
| 86 | `gunzip file.gz` (archive cut short) | archives | |
| 87 | `zstd` / `xz` / `bzip2` | archives | |
| 88 | `dd if= of=` | archives | |
| 89 | `mv src dst` (other disk) | archives | |
| 90 | `ln -s` | archives | |
| 91 | `mkdir -p` | archives | |
| 92 | `sed -i 's/a/b/' file` (disk full, read-only folder) | data | |
| 93 | `awk '...' file > out` | data | |
| 94 | `grep pattern file > out` | data | |
| 95 | `cut` / `tr` / `uniq` / `wc` | data | |
| 96 | `head` / `tail` | data | |
| 97 | `cat a b > out` | data | |
| 98 | `echo ... >> file` | shell | |
| 99 | `sha256sum -c sums.txt` | security | |
| 100 | `gpg --verify file.sig file` | security | |

## Tier 2

| # | Command | Family |
| --- | --- | --- |
| 101 | `ffmpeg -i in -c copy out` | media |
| 102 | `ffmpeg -i in out.mp4` (disk full, input cut short) | media |
| 103 | `convert in.png out.jpg` (ImageMagick) | media |
| 104 | `magick mogrify` | media |
| 105 | `pandoc in.md -o out.pdf` | media |
| 106 | `pandoc in.md -o out.html` | media |
| 107 | `pdftotext in.pdf out.txt` | media |
| 108 | `libreoffice --headless --convert-to pdf` | media |
| 109 | `tesseract img out` | media |
| 110 | `yq` | data |
| 111 | `csvkit` (`csvcut`, `csvsql`) | data |
| 112 | `duckdb -c` | data |
| 113 | `join` | data |
| 114 | `paste` / `column` | data |
| 115 | `split` | archives |
| 116 | `7z a` / `7z x` | archives |
| 117 | `aria2c` | downloads |
| 118 | `git lfs pull` | downloads |
| 119 | `git submodule update --init` | downloads |
| 120 | `git archive` | code tools |
| 121 | `gh release download` (local server) | downloads |
| 122 | `parallel` | shell |
| 123 | `timeout cmd` | shell |
| 124 | `nohup cmd &` | shell |
| 125 | `cmd &` then `wait` | shell |
| 126 | `trap` cleanup scripts | shell |
| 127 | `source file` / `. file` | shell |
| 128 | `env -i` / `sudo -u` | shell |
| 129 | `watch` / `until cmd; do sleep 1; done` | shell |
| 130 | `ssh host cmd` (local sshd) | downloads |
| 131 | `gem install` | packages |
| 132 | `bundle install` | packages |
| 133 | `composer install` | packages |
| 134 | `mvn package` | packages |
| 135 | `gradle build` | packages |
| 136 | `dnf install` | packages |
| 137 | `brew install` (macOS) | packages |
| 138 | `conda install` | packages |
| 139 | `pipx install` | packages |
| 140 | `deno run` / `deno install` | languages |
| 141 | `bun install` / `bun run` | languages |
| 142 | `rustc` program printing to a full disk | languages |
| 143 | Go program printing (`fmt.Println`) | languages |
| 144 | C program (`printf`, no `fclose` check) | languages |
| 145 | C++ program (`std::cout`) | languages |
| 146 | Java program (`System.out.println`) | languages |
| 147 | C# program (`Console.WriteLine`) | languages |
| 148 | Ruby (`puts`) | languages |
| 149 | PHP (`echo`, `file_put_contents`) | languages |
| 150 | Perl (`print`) | languages |
| 151 | Python writing a file (`open().write()` without `close`) | languages |
| 152 | Python `json.dump` to a file | languages |
| 153 | Node `fs.writeFileSync` | languages |
| 154 | Node `fs.createWriteStream` | languages |
| 155 | Node `process.stdout.write` | languages |
| 156 | Go `os.WriteFile` | languages |
| 157 | Rust `println!` | languages |
| 158 | Rust `std::fs::write` | languages |
| 159 | `kubectl apply -f` (local cluster) | containers |
| 160 | `kubectl rollout status` | containers |
| 161 | `terraform apply` (local provider) | containers |
| 162 | `helm install` | containers |
| 163 | `podman run -d` | containers |
| 164 | `ansible-playbook` (local) | containers |
| 165 | `supervisorctl start` | containers |
| 166 | `pm2 start` | containers |
| 167 | `openssl dgst -verify` | security |
| 168 | `openssl enc` | security |
| 169 | `cosign verify` | security |
| 170 | `gpg --decrypt` | security |
| 171 | `md5sum -c` | security |
| 172 | `ssh-keygen -Y verify` | security |
| 173 | `minisign -V` | security |
| 174 | `alembic upgrade head` | databases |
| 175 | `django manage.py migrate` | databases |
| 176 | `prisma migrate deploy` | databases |
| 177 | `flyway migrate` | databases |
| 178 | `knex migrate:latest` | databases |
| 179 | `rails db:migrate` | databases |
| 180 | `mongosh --eval` | databases |
| 181 | `mongodump` / `mongorestore` | databases |
| 182 | `redis-cli --rdb` | databases |
| 183 | `sqlite3 .backup` | databases |
| 184 | `sqlite3 .import file.csv` | databases |
| 185 | `psql \copy` | databases |
| 186 | `webpack` | code tools |
| 187 | `vite build` | code tools |
| 188 | `esbuild` | code tools |
| 189 | `rollup` | code tools |
| 190 | `next build` | code tools |
| 191 | `cmake --build` | code tools |
| 192 | `gcc -o prog` | code tools |
| 193 | `clang` | code tools |
| 194 | `javac` | code tools |
| 195 | `dotnet build` | code tools |
| 196 | `shellcheck` | code tools |
| 197 | `golangci-lint run` | code tools |
| 198 | `flake8` / `pylint` | code tools |
| 199 | `phpunit` | code tools |
| 200 | `rspec` | code tools |

## Tier 3

| # | Command | Family |
| --- | --- | --- |
| 201 | `install -m` | archives |
| 202 | `truncate` | archives |
| 203 | `touch` | archives |
| 204 | `chmod -R` / `chown -R` | archives |
| 205 | `rm -rf` (a file cannot be removed) | archives |
| 206 | `ln` (hard link) | archives |
| 207 | `cpio` | archives |
| 208 | `ar` | archives |
| 209 | `lz4` | archives |
| 210 | `pigz` | archives |
| 211 | `base64` | data |
| 212 | `xxd` | data |
| 213 | `od` | data |
| 214 | `iconv` | data |
| 215 | `nl` / `fold` / `fmt` | data |
| 216 | `comm` / `diff` | data |
| 217 | `patch` | code tools |
| 218 | `envsubst` | data |
| 219 | `xmllint` | data |
| 220 | `xsltproc` | data |
| 221 | `mlr` (Miller) | data |
| 222 | `datamash` | data |
| 223 | `sqlite-utils` | data |
| 224 | `qsv` / `xsv` | data |
| 225 | `rg` (ripgrep) > out | data |
| 226 | `fd` | data |
| 227 | `bat` | data |
| 228 | `exa` / `eza` | data |
| 229 | `ls > file` (GNU and BusyBox) | shell |
| 230 | `du` / `df` | shell |
| 231 | `date` / `stat` | shell |
| 232 | `basename` / `dirname` / `realpath` | shell |
| 233 | `seq` | shell |
| 234 | `yes \| head` | shell |
| 235 | `tee -a` | shell |
| 236 | `script` / `expect` | shell |
| 237 | `zsh -c` | shell |
| 238 | `fish -c` | shell |
| 239 | `busybox sh -c` | shell |
| 240 | `ksh -c` | shell |
| 241 | `flock` | shell |
| 242 | `logrotate` | shell |
| 243 | `logger` | shell |
| 244 | `at` / `batch` | shell |
| 245 | `systemd-run` | containers |
| 246 | `journalctl > file` | containers |
| 247 | `nc` (netcat) | downloads |
| 248 | `socat` | downloads |
| 249 | `ftp` / `lftp` | downloads |
| 250 | `httpie` (`http`) | downloads |
| 251 | `xh` | downloads |
| 252 | `rclone copy` (local backend) | downloads |
| 253 | `s3cmd` / `aws s3 cp` (local S3 server) | downloads |
| 254 | `gsutil cp` (local) | downloads |
| 255 | `az storage blob upload` (local Azurite) | downloads |
| 256 | `restic backup` | archives |
| 257 | `borg create` | archives |
| 258 | `duplicity` | archives |
| 259 | `tar \| ssh` backup pipe | archives |
| 260 | `mksquashfs` | archives |
| 261 | `genisoimage` | archives |
| 262 | `npm publish --dry-run` | packages |
| 263 | `twine check` | packages |
| 264 | `pip download` | packages |
| 265 | `pip wheel` | packages |
| 266 | `npm pack` | packages |
| 267 | `cargo install` | packages |
| 268 | `go install` | packages |
| 269 | `nix build` | packages |
| 270 | `snap install` | packages |
| 271 | `flatpak install` | packages |
| 272 | `dpkg -i` | packages |
| 273 | `rpm -i` | packages |
| 274 | `asdf install` / `mise install` | packages |
| 275 | `nvm install` | packages |
| 276 | `pyenv install` | packages |
| 277 | `sdkmanager` | packages |
| 278 | `luarocks install` | packages |
| 279 | `cpanm` | packages |
| 280 | `R -e "install.packages()"` | packages |
| 281 | `julia -e 'Pkg.add()'` | packages |
| 282 | `Rscript script.R > out` | languages |
| 283 | `lua script.lua > out` | languages |
| 284 | `swift` program printing | languages |
| 285 | `kotlin` program printing | languages |
| 286 | `scala` program printing | languages |
| 287 | `elixir` (`IO.puts`) | languages |
| 288 | `erlang` (`io:format`) | languages |
| 289 | `haskell` (`putStrLn`) | languages |
| 290 | `ocaml` (`print_endline`) | languages |
| 291 | `zig` program printing | languages |
| 292 | `nim` program printing | languages |
| 293 | `dart` program printing | languages |
| 294 | `tclsh` (`puts`) | languages |
| 295 | `awk` (`print > file`) | languages |
| 296 | `jupyter nbconvert --execute` | code tools |
| 297 | `sphinx-build` | code tools |
| 298 | `mkdocs build` | code tools |
| 299 | `hugo` | code tools |
| 300 | `jekyll build` | code tools |
| 301 | `latexmk` / `pdflatex` | media |
| 302 | `gs` (Ghostscript) | media |
| 303 | `qpdf` | media |
| 304 | `exiftool` | media |
| 305 | `sox` | media |
| 306 | `lame` | media |
| 307 | `optipng` / `pngquant` | media |
| 308 | `cwebp` | media |
| 309 | `rsvg-convert` | media |
| 310 | `wkhtmltopdf` | media |
| 311 | `chromium --headless --print-to-pdf` | media |
| 312 | `yt-dlp` (local server) | downloads |
| 313 | `pre-commit run` | code tools |
| 314 | `tox` / `nox` | code tools |
| 315 | `bazel build` | code tools |
| 316 | `ninja` | code tools |
| 317 | `meson compile` | code tools |
| 318 | `pip check` | packages |
| 319 | `npm audit` | security |
| 320 | `trivy` / `grype` (offline database) | security |
