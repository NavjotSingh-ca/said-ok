#!/bin/bash
sqlite3 app.db .dump > "$DUMP_PATH"
