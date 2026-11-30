"""Scan a meal photo with the NutriScan API and print the dish, NutriScore and nutrients.

Usage: python3 scan_photo.py [photo path or https URL]
Needs NUTRISCAN_KEY in the environment. Python 3.9+, standard library only.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://platform-api.nutriscan.app/v1/scans"
SAMPLE_PHOTO = "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp"


def scan(body):
    key = os.environ.get("NUTRISCAN_KEY")
    if not key:
        sys.exit("NUTRISCAN_KEY is not set. Get a free test key at https://platform.nutriscan.app "
                 "and run: export NUTRISCAN_KEY=ns_test_...")
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        # A scan can take up to 95 seconds.
        with urllib.request.urlopen(req, timeout=100) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e)["error"]
        except (ValueError, KeyError):
            err = {"code": f"http_{e.code}", "message": e.reason}
        sys.exit(f"API error {e.code} {err['code']}: {err['message']}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach the API: {e.reason}")


def main():
    photo = sys.argv[1] if len(sys.argv) > 1 else SAMPLE_PHOTO
    body = {"type": "meal"}
    if photo.startswith("https://"):
        body["image_url"] = photo
    else:
        with open(photo, "rb") as f:
            body["image_base64"] = base64.b64encode(f.read()).decode()

    result = scan(body)
    meal, t = result["meal"], result["meal"]["totals"]
    print(meal["name"])
    print(f"NutriScore {meal['nutri_score']}: {meal['nutri_score_reason']}")
    print(f"Total: {t['calories']:g} kcal, protein {t['protein_g']:g} g, "
          f"carbs {t['carbs_g']:g} g, fat {t['fat_g']:g} g")
    print()
    items = result["items"]
    name_w = max(len(i["name"]) for i in items)
    portion_w = max(len(i["portion"]["display"]) for i in items)
    for i in items:
        print(f"{i['name']:<{name_w}}  {i['portion']['display']:<{portion_w}}  "
              f"{i['calories']:>5g} kcal  {i['source']}")
    if result.get("test_mode"):
        print("\n(test key: this is the fixed sample result)")


if __name__ == "__main__":
    main()
