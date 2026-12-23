# Drafts: reports for makers

Not sent. Said OK does not post or write to anyone without the owner's yes (see the project plan).
Before any of these is sent, the result should be checked again on the newest release of the tool, because the versions here are the ones the tested systems ship.

- [libxml2 (xmllint)](xmllint-write-error-exit-0.md)
- [libxslt (xsltproc)](xsltproc-write-error-exit-0.md)
- [poppler (pdftotext)](pdftotext-write-error-exit-0.md)
- [qpdf](qpdf-write-error-exit-0.md)
- [Miller](miller-write-error-exit-0.md)
- [SoX](sox-write-error-exit-0.md)
- [TypeScript](tsc-write-error-exit-0.md)
- [OpenSSL](openssl-dgst-write-error-exit-0.md)
- [OptiPNG](optipng-write-error-exit-0.md)
- [GNU Binutils (strings)](binutils-strings-write-error-exit-0.md)
- [GNU parallel](gnu-parallel-write-error-exit-0.md)
- [BusyBox](busybox-write-error-exit-0.md)
- [Redis (redis-cli -e)](redis-cli-e-stdin.md)

Not drafted: ffmpeg 5.1 on Debian ends with 0 after a write error, but ffmpeg 6.1 on Ubuntu and Alpine ends with an error, so it looks fixed already. macOS's tar ends with 0 on an empty pipe; an empty archive may be accepted on purpose, so we would ask before calling it a bug.
