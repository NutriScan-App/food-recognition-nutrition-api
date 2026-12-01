# nutriscan: Node.js client for the NutriScan food recognition and nutrition API

Send a meal photo, a photo of a pack's nutrition label, or a text description, and get back calories, macros, 13 micronutrients and a NutriScore grade for the meal and for each item. One file, no dependencies, Node 18 or newer, ESM only.

## Install

```sh
npm install nutriscan
```

Get a free test key at [platform.nutriscan.app](https://platform.nutriscan.app) and put it in `NUTRISCAN_KEY`. A test key returns one fixed sample result and uses no credits. Live keys (`ns_live_...`) run real scans on prepaid credits.

## Quickstart

```js
import { NutriScan } from "nutriscan";

const ns = new NutriScan(); // reads NUTRISCAN_KEY, e.g. ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
const result = await ns.scan({ image: "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp" });

console.log(result.meal.name, "NutriScore", result.meal.nutri_score);
console.log(result.meal.totals.calories, "kcal,", result.meal.totals.protein_g, "g protein");
for (const item of result.items) console.log("-", item.name, item.portion.display, item.calories, "kcal");
console.log("test_mode:", result.test_mode);
```

Output from a run with a test key (the fixed sample a test key returns, whatever you send):

```text
Grilled chicken with rice and salad NutriScore B
515 kcal, 51.9 g protein
- Grilled chicken breast 150 g 248 kcal
- Steamed white rice 1 cup (158 g) 205 kcal
- Green salad with olive oil 80 g 62 kcal
test_mode: true
```

The numbers are estimates for food logging, not medical advice.

## The three inputs

```js
await ns.scan({ image: "https://example.com/lunch.jpg" });          // meal photo by URL (type "meal")
await ns.scan({ image: "./label.jpg", type: "label" });             // pack label from a file path
await ns.scan({ image: buffer, language: "de" });                   // Buffer or Uint8Array
await ns.scan({ text: "200 g low-fat quark with blueberries" });    // text (type "text")
```

An `https://` string goes as `image_url`; any other string is read as a file path and sent as `image_base64`. Optional `context` takes hints such as `{ meal_time: "lunch", cooking_method: ["grilled"] }`.

## Food search

```js
const found = await ns.searchFoods("apple", { limit: 5, country: "US" });   // 3 credits with a live key
for (const food of found.results) console.log(food.id, food.name, food.per_100g.calories, "kcal per 100 g");

const food = await ns.getFood("fd_test_apple");                             // 1 credit with a live key
console.log(food.serving.label, food.per_serving.calories, "kcal");
```

The key needs the `search` scope; keys made before December 1, 2026 are scan only and throw `NutriScanError` with code `scope_missing`. A nutrient that is not known is `null`, never 0. A test key is free and knows three sample foods (Masala Dosa, Paneer Tikka, Apple). Fields are on the [food search](https://nutriscan.app/api/docs/foods) page.

## Streaming

`stream()` yields `{ event, data }` as the scan runs: `scan.started` (keep the `id`), `items.detected` after about 10 to 15 seconds, then `scan.completed` with the full result. Ping comments are skipped.

```js
for await (const { event, data } of ns.stream({ image: "https://example.com/lunch.jpg" })) {
  if (event === "items.detected") console.log(data.items.map((i) => i.name));
  if (event === "scan.completed") console.log(data.meal.totals.calories, "kcal");
}
```

If the connection drops after `scan.started`, the scan still finishes. Fetch it with `await ns.getScan(id)`. `await ns.usage()` returns your credit numbers.

## Errors and retries

Every non-2xx answer and every stream `error` event throws `NutriScanError` with `status`, `code` and `retryAfter` (seconds or `null`).

```js
import { NutriScanError } from "nutriscan";

try {
  await ns.scan({ image: "./photo.jpg" });
} catch (err) {
  if (err instanceof NutriScanError && err.code === "no_food_detected") console.log("Ask for a new photo");
  else throw err;
}
```

The client retries `429`, `500`, `503`, `409 idempotency_in_progress` and network failures, up to `maxRetries` times (default 2). It waits for `Retry-After` when the API sends one, never more than 60 seconds. Every scan sends an `Idempotency-Key` (yours via `idempotencyKey`, or a random UUID) and retries reuse it, so a retried scan uses credits once. The request timeout is 100 seconds (`timeout` in milliseconds); streams get at least 150 seconds.

## TypeScript

Types ship in the package: `ScanResult`, `Meal`, `Item`, `Nutrients`, `Usage`, `StreamEvent` and the option types.

## Docs

- Quickstart: https://nutriscan.app/api/docs/quickstart
- Create a scan: https://nutriscan.app/api/docs/scans
- The result: https://nutriscan.app/api/docs/result
- Streaming: https://nutriscan.app/api/docs/streaming
- Errors: https://nutriscan.app/api/docs/errors
- Limits: https://nutriscan.app/api/docs/limits
- Pricing: https://nutriscan.app/api/pricing
- MCP server: https://nutriscan.app/api/docs/mcp
