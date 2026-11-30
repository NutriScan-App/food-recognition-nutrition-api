# Indian food nutrition API example

`thali.py` sends a typed Indian meal to the NutriScan API as a text scan and prints the meal totals and each item. Python 3.9+, standard library only.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
python3 examples/indian-food-nutrition-api/thali.py
python3 examples/indian-food-nutrition-api/thali.py "2 roti, 1 katori dal makhani, 1 katori jeera rice" --language hi
```

Output with a test key. A test key returns this fixed sample whatever text or language you send:

```text
Grilled chicken with rice and salad (NutriScore B)
Total: 515 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g, fiber 2.2 g, sodium 457 mg
  Grilled chicken breast, 150 g: 248 kcal
  Steamed white rice, 1 cup (158 g): 205 kcal
  Green salad with olive oil, 80 g: 62 kcal

(test key: this is the fixed sample result, not your meal)
```

## How it works

- With no argument it sends `2 roti, 1 katori dal makhani, 1 katori jeera rice`.
- `--language hi` asks for item names and the NutriScore reason in Hindi. Only the first two letters are read, and an unsupported value falls back to `en`.
- Each item's `portion.display` is a label ready to show, and `grams` gives its weight whatever unit the portion uses.

## Docs

- Create a scan (see the `language` field): https://nutriscan.app/api/docs/scans
- Indian food nutrition API: https://nutriscan.app/api/indian-food-nutrition-api
