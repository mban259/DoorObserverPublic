#!/bin/sh
# Usage: SECRET_TOKEN=... ./test.sh [OPEN|CLOSE]
set -eu
curl -s "localhost:5000/insert" \
  -H "Content-Type: text/plain" \
  -H "Authorization: ${SECRET_TOKEN:?set SECRET_TOKEN}" \
  -d "${1:-OPEN}"
echo
