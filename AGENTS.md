# Notes for coding agents

You are integrating the NutriScan API: one HTTPS endpoint that turns a meal photo, a photo of a pack's nutrition label or a line of text into calories, macros, micronutrients and a NutriScore grade. The machine-readable contract is [`openapi.yaml`](openapi.yaml). This file is the short version.

## The call

```
POST https://platform-api.nutriscan.app/v1/scans
Authorization: Bearer $NUTRISCAN_KEY
Content-Type: application/json
Idempotency-Key: <a UUID you generate per scan>
```

Body, one of:

```json
{ "type": "meal",  "image_url": "https://example.com/lunch.jpg" }
{ "type": "label", "image_base64": "<base64 of a JPEG, PNG or WebP>" }
{ "type": "text",  "text": "2 eggs and a slice of toast" }
```

Optional fields: `language` (`en`, `de`, `fr`, `es`, `it`, `pt`, `nl`, `pl`, `ru`, `tr`, `hi`, `ar`), `context` (free-text hints such as `meal_time` and `cooking_method`), `stream` (`true` for server-sent events). Unknown top-level fields are rejected with `400 invalid_request`.

Other endpoints: `GET /v1/scans/{id}` returns a past scan, `GET /v1/usage` returns the credit balance.

## The result

All three inputs return the same JSON:

- `meal.name`, `meal.nutri_score` (`A` to `E`), `meal.nutri_score_reason`
- `meal.totals`: `calories`, `protein_g`, `carbs_g`, `fat_g`, `fiber_g`, `sugar_g`, `saturated_fat_g`, `trans_fat_g`, and `micros` (an object such as `sodium_mg`, `iron_mg`, `vitamin_c_mg`)
- `items[]`: `name`, `portion.value`, `portion.unit`, `portion.display`, `grams`, the same nutrient fields, and `source` (`food_db`, `web` or `estimate`)
- `credits_used`, and on live scans `usage.credits_left`

Read `micros` by key and accept keys you do not know. The unit is the suffix of each field name.

## Rules that save you a bug

1. Keep the key on a server. Never ship it in a mobile app or in browser code. Call the API from your backend, as [`examples/meal-photo-calorie-api-web-app`](examples/meal-photo-calorie-api-web-app) does.
2. Set the HTTP timeout to 100 seconds. A scan can take up to 95. Where the host caps request time, use `"stream": true` and keep the `id` from the `scan.started` event; if the connection drops, `GET /v1/scans/{id}` returns the finished scan.
3. Send an `Idempotency-Key` on every scan and reuse it when you retry, so a retry uses credits once.
4. Errors are `{ "error": { "code": "...", "message": "..." } }`. Retry `500 scan_failed`, `503 platform_unavailable` and `429` (wait for `Retry-After` on `rate_limited`). Do not retry `400`, `401`, `402`, `403`, `413` or `422`.
5. `402 insufficient_credits` is the developer's account, not the end user. Show the user a neutral message and alert the team.
6. Images are JPEG, PNG or WebP up to 10 MB. Convert HEIC on the device. `image_url` must be public `https` with no redirect.
7. There is no barcode endpoint. To find a food by name, call `GET /v1/foods/search?q=` (3 credits per answered search, key needs the `search` scope; keys made before 2026-12-01 are scan only and get `403 scope_missing`). Results hold `id`, `name`, `serving`, `per_serving`, `per_100g` and `portions`; a nutrient that is not known is `null`, never 0. `GET /v1/foods/{id}` returns one food for 1 credit. For a sentence or a whole meal, use a text scan.
8. The numbers are estimates for food logging, not medical advice.

## Developing without spending credits

A key that starts with `ns_test_` returns a fixed sample result (grilled chicken with rice and salad, 515 kcal, NutriScore B; a pack of Greek yogurt for `"type": "label"`) with `"test_mode": true` and `"credits_used": 0`, whatever photo or text you send. It has the same JSON shape as a live result. Use it in tests and CI. The rate limit of 60 scans a minute per account counts test scans too.

## Working code to copy

| Need | File |
| --- | --- |
| Photo scan, Python | [`examples/food-recognition-api-python/scan_photo.py`](examples/food-recognition-api-python/scan_photo.py) |
| Photo scan, Node.js | [`examples/food-recognition-api-node/scan-photo.mjs`](examples/food-recognition-api-node/scan-photo.mjs) |
| Label scan | [`examples/nutrition-label-ocr-api/read_label.py`](examples/nutrition-label-ocr-api/read_label.py) |
| Text scan with retries | [`examples/calorie-api-text-to-macros/macros.py`](examples/calorie-api-text-to-macros/macros.py) |
| Food search and lookup by id | [`examples/food-search-api/search.py`](examples/food-search-api/search.py) |
| Streaming | [`examples/streaming-food-scan`](examples/streaming-food-scan) |
| Backend that hides the key | [`examples/meal-photo-calorie-api-web-app/server.mjs`](examples/meal-photo-calorie-api-web-app/server.mjs) |
| Client libraries | [`packages/python`](packages/python), [`packages/node`](packages/node) |
| MCP server configs | [`examples/mcp-nutrition-server`](examples/mcp-nutrition-server) |

## Checking this repo

`bash test.sh` compiles every file, runs the offline unit tests, and, when `NUTRISCAN_KEY` is set, runs every example against the real API.

Full docs: https://nutriscan.app/api/docs/
