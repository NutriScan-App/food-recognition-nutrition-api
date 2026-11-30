# Nutrition label OCR API example

`read_label.py` sends a photo of a pack's nutrition table to the NutriScan API with `type: "label"` and prints every nutrient in the result as a table. Python 3.9+, standard library only.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
python3 examples/nutrition-label-ocr-api/read_label.py label.jpg
python3 examples/nutrition-label-ocr-api/read_label.py label.jpg --json   # raw JSON
```

The same call with curl:

```bash
curl https://platform-api.nutriscan.app/v1/scans \
  -H "Authorization: Bearer $NUTRISCAN_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"type\": \"label\", \"image_base64\": \"$(base64 < label.jpg | tr -d '\n')\"}"
```

A test key returns a fixed label sample (a pot of Greek yogurt) whatever photo you send. To read your own label you need a live key. Output with a test key:

```text
Greek yogurt, plain 2% (pack) (NutriScore A)

calories            124 kcal
protein            17.3 g
carbs               6.6 g
fat                 3.3 g
fiber                 0 g
sugar                 6 g
saturated fat       2.1 g
trans fat             0 g
sodium               60 mg
potassium           240 mg
calcium             190 mg
...
vitamin b12         1.3 mcg
omega 3              20 mg

(test key: this is the fixed sample result, not your label)
```

## How it works

- Photograph the table itself, flat and in focus. The result follows the table, per pack or per serving.
- The script reads every key in `meal.totals` and `meal.totals.micros`, so a nutrient added later still prints.
- The unit comes from the field name: `_g` is grams, `_mg` milligrams, `_mcg` micrograms, `calories` is kcal.
- With no argument it sends the sample meal photo, which is enough to see the output shape with a test key.

## Docs

- Pack label photo: https://nutriscan.app/api/docs/scans#pack-label-photo
- The result: https://nutriscan.app/api/docs/result
- Nutrition label OCR API: https://nutriscan.app/api/nutrition-label-ocr-api
