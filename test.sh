#!/usr/bin/env bash
# Checks every example and both clients.
# Offline checks always run. Live checks run only when NUTRISCAN_KEY is set;
# a free test key from https://platform.nutriscan.app is enough and uses no credits.
set -euo pipefail
cd "$(dirname "$0")"

step() { printf '\n== %s\n' "$*"; }

step "No API key in the repo"
if grep -rIEn --exclude-dir=.git --exclude-dir=node_modules --exclude=.env \
    'ns_(test|live)_[A-Za-z0-9]{30,}' . | grep -v 'xxxxxxxx'; then
  echo "A real-looking key is in a file. Remove it and revoke the key in the console."
  exit 1
fi
echo "ok"

step "Python: compile every file"
find examples packages -name '*.py' -print0 | xargs -0 python3 -m py_compile
echo "ok"

step "Node.js: syntax check every file"
find examples packages \( -name '*.mjs' -o -name '*.js' \) -not -path '*/node_modules/*' -print0 |
  xargs -0 -n1 node --check
echo "ok"

step "Config files parse"
for f in server.json examples/mcp-nutrition-server/*.json; do
  python3 -m json.tool "$f" >/dev/null
done
bash -n examples/mcp-nutrition-server/mcp.sh
# tomllib ships with Python 3.11+, so older versions skip the TOML check.
python3 - examples/mcp-nutrition-server/codex.toml <<'PY'
import sys
if sys.version_info >= (3, 11):
    import tomllib
    tomllib.load(open(sys.argv[1], "rb"))
PY
echo "ok"

step "Client unit tests"   # the live tests inside skip themselves without a key
python3 -m unittest discover -s packages/python/tests
node --test packages/node/test.mjs

if [ -z "${NUTRISCAN_KEY:-}" ]; then
  printf '\nNUTRISCAN_KEY is not set, so the live checks were skipped.\n'
  exit 0
fi

step "Live: every example against the API"
python3 examples/food-recognition-api-python/scan_photo.py
node examples/food-recognition-api-node/scan-photo.mjs
python3 examples/nutrition-label-ocr-api/read_label.py
python3 examples/calorie-api-text-to-macros/macros.py "2 eggs and a slice of toast"
# Exit 3 means the key has no search scope (keys made before food search are scan only).
python3 examples/food-search-api/search.py apple || [ $? -eq 3 ]
python3 examples/indian-food-nutrition-api/thali.py
python3 examples/food-logging-api-telegram-bot/bot.py --selftest
python3 examples/streaming-food-scan/stream.py
node examples/streaming-food-scan/stream.mjs
node examples/meal-photo-calorie-api-web-app/server.mjs --selftest
bash examples/mcp-nutrition-server/mcp.sh

printf '\nAll checks passed.\n'
