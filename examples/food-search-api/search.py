"""Search foods by name with the NutriScan API, then fetch the first one by its id.

Usage: python3 search.py apple [--limit 5] [--country US]
Needs NUTRISCAN_KEY in the environment. Python 3.9+, standard library only.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://platform-api.nutriscan.app/v1/foods"


def get(path):
    key = os.environ.get("NUTRISCAN_KEY")
    if not key:
        sys.exit("NUTRISCAN_KEY is not set. Get a free test key at https://platform.nutriscan.app "
                 "and run: export NUTRISCAN_KEY=ns_test_...")
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)["error"]
        except (ValueError, KeyError):
            err = {"code": "unknown", "message": e.reason}
        print(f"{e.code} {err['code']}: {err['message']}", file=sys.stderr)
        # Keys made before food search existed are scan only. Exit 3 so a caller can tell.
        sys.exit(3 if err["code"] == "scope_missing" else 1)


def show(value, unit):
    return "unknown" if value is None else f"{value:g} {unit}"  # null means not known, never 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--country")
    args = p.parse_args()

    params = {"q": args.query, "limit": args.limit}
    if args.country:
        params["country"] = args.country
    found = get("/search?" + urllib.parse.urlencode(params))
    print_search(found)
    if found["results"]:
        print_food(get("/" + urllib.parse.quote(found["results"][0]["id"], safe="")))


def print_search(found):
    if not found["results"]:
        print(f"No food matches \"{found['query']}\".")
    for food in found["results"]:
        per = food["per_100g"]
        print(f"{food['id']}  {food['name']}: {show(per['calories'], 'kcal')} per 100 g, "
              f"protein {show(per['protein_g'], 'g')}")
    print(f"credits charged: {found['usage']['credits_charged']}")
    if found.get("test_mode"):
        print("(test key: it knows three sample foods and returns the ones that match your text)")


def print_food(food):
    per = food["per_serving"]
    print(f"\n{food['name']}, {food['serving']['label']}: {show(per['calories'], 'kcal')}, "
          f"protein {show(per['protein_g'], 'g')}, carbs {show(per['carbs_g'], 'g')}, fat {show(per['fat_g'], 'g')}, "
          f"magnesium {show(per['micros']['magnesium_mg'], 'mg')}")
    for portion in food["portions"]:
        print(f"  1 {portion['unit']} = {portion['grams']:g} g")


if __name__ == "__main__":
    main()
