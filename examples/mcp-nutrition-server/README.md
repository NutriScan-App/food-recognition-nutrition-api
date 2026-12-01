# Nutrition MCP server for Claude Code, Claude Desktop, Codex and Cursor

NutriScan runs a hosted MCP server at `https://platform-api.nutriscan.app/mcp` (Streamable HTTP, stateless, plain JSON answers). It signs in with your NutriScan API key in the `Authorization` header and has five tools: `analyze_meal` (a meal as text, a meal photo URL or a label photo URL), `get_scan` (an earlier scan by id), `search_foods` (foods by name, 3 credits per search with a live key), `get_food` (one food by its id, 1 credit) and `get_usage` (credits). A test key is free and `analyze_meal` returns a fixed sample; a live key spends prepaid credits, the same as the REST API.

## Run it

Claude Code, in one line (the shell fills in the key):

```bash
claude mcp add --transport http nutriscan https://platform-api.nutriscan.app/mcp --header "Authorization: Bearer $NUTRISCAN_KEY"
```

| Client | File here | Where it goes |
|---|---|---|
| Claude Code | `claude-code.mcp.json` | `.mcp.json` in your project root. It holds no key; each person sets `NUTRISCAN_KEY`. |
| Claude Desktop | `claude-desktop.json` | Settings > Developer > Edit Config (`claude_desktop_config.json`). Put your key after `Bearer`, needs Node.js for `npx mcp-remote`, restart the app. |
| Codex | `codex.toml` | `~/.codex/config.toml`. Reads the key from `NUTRISCAN_KEY`. Keep `tool_timeout_sec = 120`. |
| Cursor | `cursor.mcp.json` | Cursor's MCP config file. This is the same block as Claude Code's, which the docs give for clients that take `url` and `headers` in JSON. We have not tested it in Cursor; check Cursor's docs for the file location and `${NUTRISCAN_KEY}` support. |

Check the server from a terminal with curl, no client needed:

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
bash examples/mcp-nutrition-server/mcp.sh
```

Output with a test key (the `analyze_meal` answer is the fixed sample a test key returns):

```text
initialize: NutriScan 1.0.0, protocol 2025-06-18
tools/list: analyze_meal, get_scan, search_foods, get_food, get_usage
tools/call analyze_meal: Grilled chicken with rice and salad, NutriScore B, 515.0 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g, test_mode True
```

## How it works

- `mcp.sh` sends three JSON-RPC `POST`s with curl and parses each answer with `python3`. It exits 1 on an HTTP or JSON-RPC error and on a tool result with `isError: true`.
- The key is checked when a tool runs. With a wrong key, `initialize` and `tools/list` still work and `analyze_meal` returns `invalid_api_key`.
- A tool result carries the REST response as JSON text in `content[0].text`. Parse it to get the same object as `POST /v1/scans`.
- MCP takes photos only as a public `https` URL, with no base64 upload and no streaming.

## Docs

- MCP server: https://nutriscan.app/api/docs/mcp
- Claude Code setup: https://nutriscan.app/api/mcp/claude-code
- Claude desktop app setup: https://nutriscan.app/api/mcp/claude-desktop
- Codex setup: https://nutriscan.app/api/mcp/codex
