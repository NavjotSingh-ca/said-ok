#!/bin/bash
set -o pipefail
sqlite3 app.db .dump | cat > "$DUMP_PATH"
