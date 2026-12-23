#!/bin/bash
set -e
for f in logs/*.log; do gzip "$f"; done
