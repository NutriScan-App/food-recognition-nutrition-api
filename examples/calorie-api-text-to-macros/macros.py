"""Turn a meal description into calories and macros with the NutriScan API.

Usage: python3 macros.py "2 eggs and a slice of toast" [--language de]
Needs NUTRISCAN_KEY in the environment. Python 3.9+, standard library only.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

API = "https://platform-api.nutriscan.app/v1/scans"


def scan(body):
    key = os.environ.get("NUTRISCAN_KEY")
    if not key:
        sys.exit("NUTRISCAN_KEY is not set. Get a free test key at https://platform.nutriscan.app "
                 "and run: export NUTRISCAN_KEY=ns_test_...")
    # One key per scan. A retry with the same key and body uses credits once.
    idempotency_key = str(uuid.uuid4())
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Idempotency-Key": idempotency_key,
        },
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=100) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            try:
                err = json.load(e)["error"]
            except (ValueError, KeyError):
                err = {"code": f"http_{e.code}", "message": e.reason}
            sys.exit(f"API error {e.code} {err['code']}: {err['message']}")
        except (urllib.error.URLError, ConnectionError) as e:
            # Dropped connection: send the same request again with the same key.
            print(f"Connection failed ({getattr(e, 'reason', e)}), retry {attempt + 1} of 3",
                  file=sys.stderr)
    sys.exit("Could not reach the API after 3 tries.")


def macros(n):
    return (f"{n['calories']:g} kcal, protein {n['protein_g']:g} g, "
            f"carbs {n['carbs_g']:g} g, fat {n['fat_g']:g} g")


def main():
    p = argparse.ArgumentParser(description="Text to calories and macros.")
    p.add_argument("text", help='meal description, for example "2 eggs and a slice of toast"')
    p.add_argument("--language", default="en", help="language of the names, for example de")
    a = p.parse_args()

    result = scan({"type": "text", "text": a.text, "language": a.language})
    print(f"{result['meal']['name']}: {macros(result['meal']['totals'])}")
    for item in result["items"]:
        print(f"  {item['name']} ({item['portion']['display']}): {macros(item)}")
    if result.get("test_mode"):
        print("\n(test key: this is the fixed sample result, not your text)")


if __name__ == "__main__":
    main()
