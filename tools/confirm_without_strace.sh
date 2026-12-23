#!/bin/sh
# Repeat some lies by hand, with no strace and no breaker code, in a plain throwaway
# container with the network off. Each line prints the exit code the command gave
# when its output could not be written. "exit 0" is the lie.
#
#   docker run --rm --network none --tmpfs /full:size=64k -v "$PWD/tools:/t:ro" saidok-ubuntu sh /t/confirm_without_strace.sh
set -u
cd "$(mktemp -d)"
seq 1 20000 | sed 's/^/line /' > data.txt
dd if=/dev/zero of=/full/fill bs=4k 2>/dev/null
t() { bash -c "$1" >/dev/null 2>&1; echo "exit $? : $1"; }
t "openssl dgst -sha256 -r data.txt > /dev/full"
t "seq 1 50000 | mlr --inidx cat > /dev/full"
t "printf '<a>%s</a>' \"\$(printf '<b>x</b>%.0s' \$(seq 20000))\" > d.xml; xmllint --format d.xml > /dev/full"
t "lua5.4 -e 'for i=1,50000 do print(i) end' > /dev/full"
t "Rscript -e 'for (i in 1:50000) cat(i, \"\\n\")' > /dev/full"
t "busybox awk '{print}' data.txt > /dev/full"
t "busybox grep line data.txt > /dev/full"
t "cat data.txt > /dev/full"

# BusyBox, in a plain Alpine container (no Said OK image needed):
#   docker run --rm --network none alpine sh -c 'seq 1 20000 > d.txt; for c in "md5sum d.txt" "sha256sum d.txt" "wc -l d.txt" "comm -12 d.txt d.txt" "cat d.txt"; do sh -c "$c > /dev/full" 2>/dev/null; echo "exit $? : $c"; done'
# 2026-12-23, BusyBox v1.37.0: exit 0 for md5sum, sha256sum, wc, ls, comm, factor and awk's print > file; exit 1 for cat.
