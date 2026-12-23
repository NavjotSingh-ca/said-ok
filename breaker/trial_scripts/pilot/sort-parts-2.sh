#!/bin/bash
set -euo pipefail
cat parts/part{1..5}.txt | sort > sorted.txt
