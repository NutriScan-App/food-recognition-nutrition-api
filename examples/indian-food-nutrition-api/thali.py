"""Get nutrients for an Indian meal described in text, with the NutriScan API.

Usage: python3 thali.py ["2 roti, 1 katori dal makhani, 1 katori jeera rice"] [--language hi]
Needs NUTRISCAN_KEY in the environment. Python 3.9+, standard library only.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://platform-api.nutriscan.app/v1/scans"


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
    p = argparse.ArgumentParser(description="Nutrients for an Indian meal.")
    p.add_argument("text", nargs="?", default="2 roti, 1 katori dal makhani, 1 katori jeera rice")
    p.add_argument("--language", default="en", help="hi returns names in Hindi")
    a = p.parse_args()

    result = scan({"type": "text", "text": a.text, "language": a.language})
    meal, t = result["meal"], result["meal"]["totals"]
    print(f"{meal['name']} (NutriScore {meal['nutri_score']})")
    print(f"Total: {t['calories']:g} kcal, protein {t['protein_g']:g} g, carbs {t['carbs_g']:g} g, "
          f"fat {t['fat_g']:g} g, fiber {t['fiber_g']:g} g, sodium {t['micros']['sodium_mg']:g} mg")
    for item in result["items"]:
        print(f"  {item['name']}, {item['portion']['display']}: {item['calories']:g} kcal")
    if result.get("test_mode"):
        print("\n(test key: this is the fixed sample result, not your meal)")


if __name__ == "__main__":
    main()
