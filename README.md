<div align="center">

<h1>Food recognition and nutrition API</h1>

<p><b>Send a meal photo, a nutrition label or a line of text. Get back calories, macros, 21 nutrients per item and a NutriScore, as JSON.</b><br>
Runnable examples for the NutriScan API in curl, Python and Node.js, with an MCP server for AI agents.</p>

<p>
<a href="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml/badge.svg"></a>
<img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white">
<img alt="Node.js 18+" src="https://img.shields.io/badge/node-18%2B-5FA04E?logo=nodedotjs&logoColor=white">
<img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-2ea44f">
<a href="examples/mcp-nutrition-server"><img alt="MCP server" src="https://img.shields.io/badge/MCP-server-d97757"></a>
<a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p><a href="#try-it">Try it</a> · <a href="#examples">Examples</a> · <a href="#mcp-server">MCP server</a> · <a href="#python-and-nodejs-clients">Clients</a> · <a href="https://nutriscan.app/api/docs/">API docs</a></p>

<p><b>English</b> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.webp">
  <img alt="A photo of grilled chicken with quinoa and broccoli, and the result as an app could show it: NutriScore A, 501 kcal, 57.1 g protein, 45.4 g carbs, 9.3 g fat, and one line per food item with its portion and calories" src="docs/hero-light.webp" width="520">
</picture>

<sub>An example result for this plate, shown the way your app could display it.</sub>

</div>

<br>

The NutriScan API is the engine behind the meal scan in the [NutriScan app](https://nutriscan.app) (150,000+ downloads, rated 4.6), opened up as one HTTPS endpoint. You post a photo or a sentence. The response names the dish, lists every item with its portion, and gives calories, macros, 13 micronutrients and a NutriScore grade from A to E.

This repo holds examples you can run in a minute with a free test key. The written docs are at [nutriscan.app/api/docs](https://nutriscan.app/api/docs/).

## Try it

Sign in at [platform.nutriscan.app](https://platform.nutriscan.app) with your email and copy a test key. It costs nothing.

```sh
export NUTRISCAN_KEY="ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

curl https://platform-api.nutriscan.app/v1/scans \
  -H "Authorization: Bearer $NUTRISCAN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type": "meal", "image_url": "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp"}'
```

```json
{
  "id": "scn_SzAxwr3Bm1JFu7TmtTGY6p6v",
  "status": "succeeded",
  "meal": {
    "name": "Grilled chicken with rice and salad",
    "nutri_score": "B",
    "nutri_score_reason": "Lean protein and vegetables balance the rice; moderate sodium from the marinade.",
    "totals": {
      "calories": 515.0, "protein_g": 51.9, "carbs_g": 47.7, "fat_g": 11.1,
      "fiber_g": 2.2, "sugar_g": 1.6, "saturated_fat_g": 2.3, "trans_fat_g": 0.0,
      "micros": { "sodium_mg": 457.0, "potassium_mg": 645.0, "iron_mg": 4.2, "vitamin_c_mg": 14.0 }
    }
  },
  "items": [
    {
      "name": "Grilled chicken breast",
      "portion": { "value": 150, "unit": "g", "display": "150 g" },
      "grams": 150,
      "calories": 248.0, "protein_g": 46.5, "carbs_g": 0.0, "fat_g": 5.4,
      "source": "food_db"
    }
  ],
  "test_mode": true,
  "credits_used": 0
}
```

That is a real response, shortened. The full one has 13 fields in `micros` and 3 entries in `items`. A test key does not look at your photo. It returns this fixed sample (a pack of Greek yogurt for `label` scans) and uses no credits. The JSON has the same shape as a live scan, so you can build your parser and your screens before you pay for anything.

## Three inputs, one endpoint

Everything goes to `POST /v1/scans`. The `type` field picks the input, and all three return the same JSON.

| You send | `type` | What comes back | Example |
| --- | --- | --- | --- |
| A photo of a plate, a bowl or a takeaway box | `meal` | The dish, each item with an estimated portion, nutrients per item and for the meal | [Python](examples/food-recognition-api-python), [Node.js](examples/food-recognition-api-node) |
| A photo of the nutrition table on a pack | `label` | The table as JSON, per pack or per serving | [Label OCR](examples/nutrition-label-ocr-api) |
| A sentence such as "2 eggs and a slice of toast" | `text` | Calories and nutrients for what the sentence describes | [Text to macros](examples/calorie-api-text-to-macros) |

Each result has 21 nutrients for the meal and for every item (calories, 7 macro fields, 13 micronutrients), a NutriScore with a one-sentence reason, and names in one of 12 languages.

## Food search

`GET /v1/foods/search?q=apple` finds foods by name, and `GET /v1/foods/{id}` returns one food by its id. Each food has a serving, nutrients per serving and per 100 g, and its portion units. A search uses 3 credits and a lookup uses 1; a test key is free and knows three sample foods. The key needs the `search` scope.

```sh
curl "https://platform-api.nutriscan.app/v1/foods/search?q=apple&limit=5" \
  -H "Authorization: Bearer $NUTRISCAN_KEY"
```

Example: [`food-search-api`](examples/food-search-api). Reference: [food search docs](https://nutriscan.app/api/docs/foods).

## Examples

Every folder is one small program with no dependencies. Copy the file you need.

| Folder | What it does |
| --- | --- |
| [`food-recognition-api-python`](examples/food-recognition-api-python) | Scans a photo from disk or a URL and prints the dish, the NutriScore and a line per item |
| [`food-recognition-api-node`](examples/food-recognition-api-node) | The same in Node.js with the built-in `fetch` |
| [`nutrition-label-ocr-api`](examples/nutrition-label-ocr-api) | Reads the nutrition table on a pack photo and prints it as a table or JSON |
| [`calorie-api-text-to-macros`](examples/calorie-api-text-to-macros) | Turns a typed meal into calories and macros, with safe retries |
| [`food-search-api`](examples/food-search-api) | Finds foods by name and fetches one by its id, with nutrients per serving and per 100 g |
| [`streaming-food-scan`](examples/streaming-food-scan) | Shows the detected items while the scan is still running (server-sent events) |
| [`meal-photo-calorie-api-web-app`](examples/meal-photo-calorie-api-web-app) | A one-file web app where you upload a photo and see the result card. The key stays on the server |
| [`food-logging-api-telegram-bot`](examples/food-logging-api-telegram-bot) | A Telegram bot that logs a meal from a photo or a message |
| [`indian-food-nutrition-api`](examples/indian-food-nutrition-api) | A text scan of an Indian meal, with names in English or Hindi |
| [`mcp-nutrition-server`](examples/mcp-nutrition-server) | Config files for Claude Code, Claude Desktop, Codex and Cursor |

Run any of them from the repo root:

```sh
git clone https://github.com/NutriScan-App/food-recognition-nutrition-api && cd food-recognition-nutrition-api
python3 examples/food-recognition-api-python/scan_photo.py
```

## MCP server

AI agents can call the same scan through the hosted MCP server at `https://platform-api.nutriscan.app/mcp`. It has five tools: `analyze_meal`, `get_scan`, `search_foods`, `get_food` and `get_usage`. In Claude Code:

```sh
claude mcp add --transport http nutriscan https://platform-api.nutriscan.app/mcp \
  --header "Authorization: Bearer $NUTRISCAN_KEY"
```

Configs for the Claude desktop app, Codex and Cursor are in [`examples/mcp-nutrition-server`](examples/mcp-nutrition-server). The registry manifest is [`server.json`](server.json).

## Python and Node.js clients

Two small clients live in [`packages/`](packages). Each is one file with no dependencies. They pick `image_url` or `image_base64` for you, send an idempotency key with every scan so a retry never costs twice, and raise one error type that carries the API's error code.

```python
from nutriscan import NutriScan

ns = NutriScan()                      # reads NUTRISCAN_KEY
result = ns.scan("lunch.jpg")         # a path, bytes or an https URL
print(result["meal"]["name"], result["meal"]["totals"]["calories"])
```

```js
import { NutriScan } from "nutriscan";

const ns = new NutriScan();           // reads NUTRISCAN_KEY
const { meal } = await ns.scan({ text: "2 eggs and a slice of toast" });
console.log(meal.name, meal.totals.calories);
```

Install the one you need:

```sh
pip install nutriscan      # Python 3.9+
npm install nutriscan      # Node.js 18+
```

## For coding agents

Point your agent at [`AGENTS.md`](AGENTS.md) and [`openapi.yaml`](openapi.yaml). Between them they hold the endpoint, the request fields, the result schema and every error code, which is enough to write an integration without opening a browser. The spec also imports into Postman and other API tools.

## Pricing

Test keys are free. Live scans use prepaid credits at $0.001 each. A typical meal photo uses about 65 credits, which is about $0.065. Packs start at $49, credits never expire, and there is no subscription. Each result reports its exact cost in `credits_used`. Details are on the [pricing page](https://nutriscan.app/api/pricing).

## Limits

- Photos are JPEG, PNG or WebP, up to 10 MB. HEIC is not supported yet.
- A scan can take up to 95 seconds. Set your HTTP timeout to 100 seconds or use streaming.
- 60 scans a minute per account. Email support@nutriscan.app for more.
- Food search needs a key with the `search` scope and is limited to 60 calls a minute per account. Keys made before December 1, 2026 are scan only.
- There is no barcode endpoint. For a packaged food, send a photo of its nutrition label.
- The numbers are estimates for food logging. Do not use them for medical decisions.

The full list is on the [limits page](https://nutriscan.app/api/docs/limits), and every error code is on the [errors page](https://nutriscan.app/api/docs/errors).

## What is open source here

The code in this repo is MIT licensed. Copy it into your product. The API it calls is a hosted, paid service covered by the [NutriScan terms](https://nutriscan.app/terms-of-use).

If an example has a bug, open an issue. For anything about your account or your scans, email support@nutriscan.app.

## License

MIT
