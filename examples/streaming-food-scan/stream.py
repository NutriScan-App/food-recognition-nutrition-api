"""Stream a meal photo scan from the NutriScan API and print each event as it arrives.

Usage: python3 stream.py [https photo URL]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://platform-api.nutriscan.app/v1/scans"
SAMPLE = "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp"

key = os.environ.get("NUTRISCAN_KEY")
if not key:
    sys.exit("Set NUTRISCAN_KEY first. Get a free test key at https://platform.nutriscan.app")
headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
t0 = time.time()


def log(msg):
    print(f"{time.time() - t0:5.1f}s  {msg}", flush=True)


def fail(status, error):
    error = error or {}
    sys.exit(f"Error {status} {error.get('code')}: {error.get('message')}")


def print_totals(scan):
    t = scan["meal"]["totals"]
    log(f"scan.completed  {scan['meal']['name']}, NutriScore {scan['meal']['nutri_score']}")
    print(f"        {t['calories']} kcal, protein {t['protein_g']} g, carbs {t['carbs_g']} g, fat {t['fat_g']} g")


def read_error(err):
    try:
        return json.loads(err.read()).get("error")
    except ValueError:
        return None


body = {"type": "meal", "image_url": sys.argv[1] if len(sys.argv) > 1 else SAMPLE, "stream": True}
req = urllib.request.Request(API, data=json.dumps(body).encode(), headers=headers, method="POST")
try:
    resp = urllib.request.urlopen(req, timeout=150)  # a streamed scan can run up to 140 seconds
except urllib.error.HTTPError as err:
    # Errors found before the scan starts (bad key, bad body, rate limit, credits) come back as plain JSON.
    fail(err.code, read_error(err))

if not resp.headers.get("Content-Type", "").startswith("text/event-stream"):
    fail(resp.status, json.loads(resp.read()).get("error"))

scan_id, done, event = None, False, None
try:
    for raw in resp:
        line = raw.decode().rstrip("\r\n")
        if line.startswith("event: "):
            event = line[7:]
        elif line.startswith("data: ") and event:
            payload = json.loads(line[6:])
            if event == "scan.started":
                scan_id = payload["id"]
                log(f"scan.started    {scan_id}")
            elif event == "items.detected":
                log(f"items.detected  {payload['dish_name']}")
                for item in payload["items"]:
                    print(f"        {item['name']}, {item['portion']}")
            elif event == "scan.completed":
                print_totals(payload)
                done = True
            elif event == "error":
                fail(payload["status"], payload["error"])
        elif line == "":
            event = None  # a blank line ends an event; ": ping" comment lines fall through here
except OSError as err:
    if not scan_id:
        raise
    log(f"stream dropped ({err})")

# The scan keeps running if the connection drops. Collect it by id.
if not done:
    if not scan_id:
        fail(0, {"code": "no_scan_id", "message": "The stream ended before scan.started."})
    get = urllib.request.Request(f"{API}/{scan_id}", headers=headers)
    scan, status = {}, 0
    for _ in range(30):  # 30 x 5 s covers the 140 s a streamed scan can run
        time.sleep(5)
        try:
            with urllib.request.urlopen(get, timeout=100) as r:
                status, scan = r.status, json.loads(r.read())
        except urllib.error.HTTPError as err:
            fail(err.code, read_error(err))
        if scan.get("status") != "processing":
            break
    if scan.get("status") != "succeeded":
        code = (scan.get("error") or {}).get("code") or scan.get("status")
        fail(status, {"code": code, "message": f"Scan {scan_id} ended as {scan.get('status')}."})
    log(f"fetched {scan_id} with GET /v1/scans/{{id}}")
    print_totals(scan)
