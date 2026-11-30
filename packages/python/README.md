# nutriscan: Python client for the NutriScan food recognition and nutrition API

Send a meal photo, a photo of a pack's nutrition label, or a text description, and get back calories, macros, micronutrients and a NutriScore for each item. One module, standard library only, Python 3.9 and later.

## Install

The package is not on PyPI yet. Install it from this repo:

```bash
pip install "nutriscan @ git+https://github.com/NutriScan-App/food-recognition-nutrition-api#subdirectory=packages/python"
```

Every new account at [platform.nutriscan.app](https://platform.nutriscan.app) comes with a free test key (`ns_test_...`). It returns one fixed sample result and uses no credits, so you can build against it before you buy prepaid credits for a live key (`ns_live_...`).

## Quickstart

```python
from nutriscan import NutriScan

client = NutriScan()  # reads NUTRISCAN_KEY, or pass NutriScan("ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
result = client.scan("https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp")

meal = result["meal"]
print(meal["name"], "| NutriScore", meal["nutri_score"])
print(meal["totals"]["calories"], "kcal,", meal["totals"]["protein_g"], "g protein")
for item in result["items"]:
    print("-", item["name"], item["portion"]["display"], item["calories"], "kcal")
```

Output with a test key, which always returns this fixed sample:

```text
Grilled chicken with rice and salad | NutriScore B
515.0 kcal, 51.9 g protein
- Grilled chicken breast 150 g 248.0 kcal
- Steamed white rice 1 cup (158 g) 205.0 kcal
- Green salad with olive oil 80 g 62.0 kcal
```

Results come back as plain dicts with the JSON fields described on [the result](https://nutriscan.app/api/docs/result) page. Read `micros` by key, since new nutrients can appear. The numbers are estimates for food logging, not medical advice.

## The three inputs

```python
client.scan("lunch.jpg")                                   # meal photo from a file path
client.scan(photo_bytes, type="label", language="fr")       # nutrition label, raw bytes
client.scan(text="200 g low-fat quark with blueberries")    # text, type "text" is set for you
```

An image can be a file path, `bytes`, or an `https://` URL. Paths and bytes go up as `image_base64`, URLs as `image_url`. `type` defaults to `meal` for images. There is no food search or barcode endpoint: to look up one food, send it as text with an amount. Optional `context` hints (`meal_time`, `cooking_method` and others) are listed under [create a scan](https://nutriscan.app/api/docs/scans).

## Streaming

```python
for event in client.stream("https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp"):
    if event["event"] == "items.detected":
        print("Items:", [i["name"] for i in event["data"]["items"]])
    elif event["event"] == "scan.completed":
        print(event["data"]["meal"]["totals"]["calories"], "kcal")
```

Each event is `{"event": name, "data": parsed JSON}`. Keep the `id` from `scan.started`: if the connection drops, `client.get_scan(id)` returns the finished scan.

## Errors and retries

Every non-2xx answer, and an `error` event in a stream, raises `NutriScanError` with `.status`, `.code`, `.message` and `.retry_after`.

```python
from nutriscan import NutriScanError

try:
    client.scan("empty-table.jpg")
except NutriScanError as e:
    print(e.status, e.code, e.message)  # 422 no_food_detected ...
```

The client retries `429`, `500`, `503` and `409 idempotency_in_progress` up to `max_retries` times (default 2), plus dropped connections. It waits for `Retry-After` when the API sends one, never more than 60 seconds. Each scan sends an `Idempotency-Key` (yours, or a fresh UUID) and reuses it on retries, so a retry uses credits once. The HTTP timeout is 100 seconds, because a scan can take up to 95.

`client.usage()` returns your credit numbers.

## Docs

- [Quickstart](https://nutriscan.app/api/docs/quickstart) and [authentication](https://nutriscan.app/api/docs/authentication)
- [Create a scan](https://nutriscan.app/api/docs/scans), [the result](https://nutriscan.app/api/docs/result), [streaming](https://nutriscan.app/api/docs/streaming)
- [Errors](https://nutriscan.app/api/docs/errors), [limits](https://nutriscan.app/api/docs/limits), [pricing](https://nutriscan.app/api/pricing)
- [NutriScan API overview](https://nutriscan.app/api/)

MIT licensed.
