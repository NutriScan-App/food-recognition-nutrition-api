# Meal photo calorie API: a small web app

`server.mjs` is a one-file web app. The page lets you pick a meal photo, preview it and scan it; the result card shows the dish, its NutriScore grade, calories, protein, carbs, fat and each item with its portion. Node 18+, no npm packages, no framework.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
node examples/meal-photo-calorie-api-web-app/server.mjs             # open http://localhost:3000
PORT=8080 node examples/meal-photo-calorie-api-web-app/server.mjs
node examples/meal-photo-calorie-api-web-app/server.mjs --selftest
```

`--selftest` starts the server on a random port, loads the page, downloads the sample photo and posts it to its own `/scan`. Output with a test key, which returns the fixed sample result whatever photo you send:

```text
selftest ok: GET / served the page, POST /scan returned Grilled chicken with rice and salad, 515 kcal
```

The numbers are estimates for food logging, not medical advice.

## How it works

- The API key stays on the server. The browser posts the photo to `/scan`, and the server adds the `Authorization` header when it calls NutriScan. Never put the key in page code.
- `POST /scan` takes the photo as the raw request body. It answers `415` for anything but JPEG, PNG or WebP and `413` for a body over 10 MB, the API's image limit, before it calls NutriScan.
- The server sends the photo as `image_base64` with `type: "meal"` and returns the API's JSON and status code as they are, errors included.
- The page builds the result card with `textContent`, so names from the API never run as HTML.
- A scan can take up to 95 seconds, so the server waits up to 100.

## Docs

- Create a scan: https://nutriscan.app/api/docs/scans
- Image limits: https://nutriscan.app/api/docs/limits
- Errors: https://nutriscan.app/api/docs/errors
- Authentication: https://nutriscan.app/api/docs/authentication
