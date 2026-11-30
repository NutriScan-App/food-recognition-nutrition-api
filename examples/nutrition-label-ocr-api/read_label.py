"""Read a pack's nutrition label with the NutriScan API and print every nutrient.

Usage: python3 read_label.py [label photo path or https URL] [--json]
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
UNITS = {"g": "g", "mg": "mg", "mcg": "mcg"}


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


def nutrient_rows(totals):
    """Yield (name, value, unit) for every nutrient. The unit comes from the
    field-name suffix, so a micronutrient added later still prints."""
    fields = {k: v for k, v in totals.items() if k != "micros"}
    fields.update(totals.get("micros", {}))
    for key, value in fields.items():
        if key == "calories":
            yield "calories", value, "kcal"
            continue
        name, _, suffix = key.rpartition("_")
        if suffix in UNITS:
            yield name.replace("_", " "), value, UNITS[suffix]
        else:
            yield key.replace("_", " "), value, ""


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    photo = args[0] if args else SAMPLE_PHOTO
    body = {"type": "label"}
    if photo.startswith("https://"):
        body["image_url"] = photo
    else:
        with open(photo, "rb") as f:
            body["image_base64"] = base64.b64encode(f.read()).decode()

    result = scan(body)
    if "--json" in sys.argv:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    print(f"{result['meal']['name']} (NutriScore {result['meal']['nutri_score']})\n")
    rows = list(nutrient_rows(result["meal"]["totals"]))
    w = max(len(r[0]) for r in rows)
    for name, value, unit in rows:
        print(f"{name:<{w}}  {value:>8g} {unit}")
    if result.get("test_mode"):
        print("\n(test key: this is the fixed sample result, not your label)")


if __name__ == "__main__":
    main()
