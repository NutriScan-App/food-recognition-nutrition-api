#!/usr/bin/env bash
# Talk to the NutriScan MCP server with curl: initialize, tools/list, then one analyze_meal call.
# Usage: NUTRISCAN_KEY=ns_test_... bash mcp.sh
set -euo pipefail

URL="https://platform-api.nutriscan.app/mcp"

if [ -z "${NUTRISCAN_KEY:-}" ]; then
  echo "Set NUTRISCAN_KEY first. Get a free test key at https://platform.nutriscan.app" >&2
  exit 1
fi

# Prints a short summary of one JSON-RPC answer. Exits 1 on a JSON-RPC error or a tool result with isError.
read -r -d '' SUMMARY <<'PY' || true
import json, sys
name, status = sys.argv[1], sys.argv[2]
try:
    msg = json.load(sys.stdin)
except ValueError:
    sys.exit(f"{name}: HTTP {status}, the answer is not JSON")
if "error" in msg:
    err = msg["error"]
    sys.exit(f"{name}: HTTP {status}, JSON-RPC error {err['code']}: {err['message']}")
r = msg["result"]
if name == "initialize":
    info = r["serverInfo"]
    print(f"initialize: {info['title']} {info['version']}, protocol {r['protocolVersion']}")
elif name == "tools/list":
    print("tools/list: " + ", ".join(t["name"] for t in r["tools"]))
else:
    data = json.loads(r["content"][0]["text"])
    if r.get("isError"):
        err = data.get("error", {})
        sys.exit(f"{name}: {err.get('code')}: {err.get('message')}")
    m, t = data["meal"], data["meal"]["totals"]
    print(f"{name}: {m['name']}, NutriScore {m['nutri_score']}, {t['calories']} kcal, "
          f"protein {t['protein_g']} g, carbs {t['carbs_g']} g, fat {t['fat_g']} g, test_mode {data.get('test_mode', False)}")
PY

# Send one JSON-RPC message with curl and summarise the answer.
step() {
  local name="$1" body="$2" out status
  out=$(curl -sS --max-time 120 -w '\n%{http_code}' "$URL" \
    -H "Authorization: Bearer $NUTRISCAN_KEY" \
    -H "Content-Type: application/json" \
    -d "$body") || { echo "$name: curl failed" >&2; exit 1; }
  status="${out##*$'\n'}"
  printf '%s' "${out%$'\n'*}" | python3 -c "$SUMMARY" "$name" "$status"
}

step initialize '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1.0"}}}'
step tools/list '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
step "tools/call analyze_meal" '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"analyze_meal","arguments":{"type":"text","text":"2 eggs and a slice of toast"}}}'
