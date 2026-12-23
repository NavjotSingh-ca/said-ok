#!/bin/bash
for f in logs/*.log; do gzip "$f"; done
