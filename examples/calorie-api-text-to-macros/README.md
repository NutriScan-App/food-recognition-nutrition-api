# Calorie API: text to calories and macros

`macros.py` sends a meal description to the NutriScan API with `type: "text"` and prints calories, protein, carbs and fat for the meal and for each item. Python 3.9+, standard library only.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
python3 examples/calorie-api-text-to-macros/macros.py "2 eggs and a slice of toast"
python3 examples/calorie-api-text-to-macros/macros.py "200 g Magerquark mit Heidelbeeren" --language de
```

Output with a test key. A test key returns this fixed sample whatever text you send:

```text
Grilled chicken with rice and salad: 515 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g
  Grilled chicken breast (150 g): 248 kcal, protein 46.5 g, carbs 0 g, fat 5.4 g
  Steamed white rice (1 cup (158 g)): 205 kcal, protein 4.3 g, carbs 44.5 g, fat 0.4 g
  Green salad with olive oil (80 g): 62 kcal, protein 1.1 g, carbs 3.2 g, fat 5.3 g

(test key: this is the fixed sample result, not your text)
```

## How it works

- To look up one food with an amount, send it as text, such as `"150 g grilled chicken breast"`. To find a food by name and pick from a list, use food search: [`food-search-api`](../food-search-api).
- Each run makes one `Idempotency-Key` (a UUID). If the connection drops, the script sends the same body with the same key, up to 3 times, so a retried scan uses credits once.
- An HTTP error from the API is not retried: the script prints `error.code` and `error.message` and exits with status 1.
- `--language` sets the language of the names. Text can be up to 2,000 characters.

## Docs

- Text input: https://nutriscan.app/api/docs/scans#text
- Idempotency: https://nutriscan.app/api/docs/scans#idempotency
- Calorie API: https://nutriscan.app/api/calorie-api
- Nutrition analysis API: https://nutriscan.app/api/nutrition-analysis-api
