# Food search API: find a food by name, fetch it by id

`search.py` calls `GET /v1/foods/search` with a food name, prints each match with its calories per 100 g, then fetches the first match with `GET /v1/foods/{id}` and prints its serving and portion units. Python 3.9+, standard library only.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
python3 examples/food-search-api/search.py apple
python3 examples/food-search-api/search.py "greek yogurt" --limit 5 --country US
```

Output with a test key. A test key knows three sample foods (Masala Dosa, Paneer Tikka, Apple) and returns the ones whose name matches your text, so `"greek yogurt"` prints no match until you use a live key:

```text
fd_test_apple  Apple: 52 kcal per 100 g, protein 0.3 g
credits charged: 0
(test key: it knows three sample foods and returns the ones that match your text)

Apple, 1 medium (182 g): 94.64 kcal, protein 0.55 g, carbs 25.12 g, fat 0.36 g, magnesium unknown
  1 small = 149 g
  1 medium = 182 g
```

## How it works

- The key needs the `search` scope. Keys made before December 1, 2026 are scan only and get `403 scope_missing`; the script exits with status 3. Create a new key in the console.
- A live key spends 3 credits per answered search, an empty result included, and 1 credit per lookup by id. Error answers and test keys cost nothing.
- A nutrient the API does not know is `null`. The script prints "unknown" and never treats it as 0.
- The same food keeps the same id, so store the id with a logged food and fetch it again later for 1 credit.
- `--country` takes a two-letter code or a country name and returns regional values. Without it the values are global.
- For a sentence such as "2 eggs and a slice of toast", use a text scan: [`calorie-api-text-to-macros`](../calorie-api-text-to-macros).

## Docs

- Food search reference: https://nutriscan.app/api/docs/foods
- Food search API: https://nutriscan.app/api/food-search-api
- Food database API: https://nutriscan.app/api/food-database-api
