#!/bin/bash
set -o pipefail
node report.js | cat > "$REPORT_PATH"
