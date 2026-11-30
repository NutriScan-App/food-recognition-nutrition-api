# Food recognition API in Node.js

`scan-photo.mjs` sends a meal photo to the NutriScan API and prints the dish name, its NutriScore, the meal totals and one line per food item. Node 18+, no npm packages.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
node examples/food-recognition-api-node/scan-photo.mjs                    # sample photo
node examples/food-recognition-api-node/scan-photo.mjs lunch.jpg          # local file
node examples/food-recognition-api-node/scan-photo.mjs https://example.com/lunch.jpg
```

Output with a test key. A test key returns this fixed sample whatever photo you send:

```text
Grilled chicken with rice and salad
NutriScore B: Lean protein and vegetables balance the rice; moderate sodium from the marinade.
Total: 515 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g

Grilled chicken breast         150 g               248 kcal  food_db
Steamed white rice             1 cup (158 g)       205 kcal  food_db
Green salad with olive oil     80 g                 62 kcal  web

(test key: this is the fixed sample result)
```

Get a free test key at https://platform.nutriscan.app. A live key runs real scans on prepaid credits.

## How it works

- An argument that starts with `https://` goes as `image_url`. Anything else is read from disk and sent as `image_base64`. JPEG, PNG and WebP work; HEIC does not.
- `image_url` must be public. The API fetches it once, follows no redirects and gives up after 5 seconds.
- `AbortSignal.timeout(100_000)` sets the timeout to 100 seconds, because a scan can take up to 95.
- `source` on each item says where its numbers came from, for example `food_db` or `web`.
- On an API error the script prints the status, `error.code` and `error.message` and exits with status 1.

## Docs

- Create a scan: https://nutriscan.app/api/docs/scans
- The result: https://nutriscan.app/api/docs/result
- Food recognition API: https://nutriscan.app/api/food-recognition-api
