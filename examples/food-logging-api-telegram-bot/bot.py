"""Telegram bot that logs meals from photos or text with the NutriScan API.

Usage:
  python3 bot.py             run the bot (needs TELEGRAM_BOT_TOKEN and NUTRISCAN_KEY)
  python3 bot.py --selftest  one text scan, print the reply (needs only NUTRISCAN_KEY)

Python 3.9+, standard library only. Both keys stay on the machine running the bot.
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://platform-api.nutriscan.app/v1/scans"
RETRY = {429, 500, 503}

# Neutral replies, from "What to show your users" on the errors page.
USER_MESSAGES = {
    "no_food_detected": "We could not find food in this photo. Try again with the plate in the frame.",
}
DEFAULT_USER_MESSAGE = "Scanning is paused, try again soon."


class ScanError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.code = code


def nutriscan_key():
    key = os.environ.get("NUTRISCAN_KEY")
    if not key:
        sys.exit("NUTRISCAN_KEY is not set. Get a free test key at https://platform.nutriscan.app "
                 "and run: export NUTRISCAN_KEY=ns_test_...")
    return key


def scan(body):
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {nutriscan_key()}",
            "Content-Type": "application/json",
            # Same key on every retry, so a retried scan uses credits once.
            "Idempotency-Key": str(uuid.uuid4()),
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
            if (e.code in RETRY or err["code"] == "idempotency_in_progress") and attempt < 2:
                time.sleep(int(e.headers.get("Retry-After") or 2 ** attempt))
                continue
            raise ScanError(e.code, err["code"], err["message"])
        except (urllib.error.URLError, ConnectionError) as e:
            # Dropped connection: send the same request again with the same key.
            if attempt == 2:
                raise ScanError(0, "network_error", str(getattr(e, "reason", e)))
    raise ScanError(0, "gave_up", "no answer after 3 tries")


def format_reply(result: dict) -> str:
    meal, t = result["meal"], result["meal"]["totals"]
    lines = [
        meal["name"],
        f"NutriScore {meal['nutri_score']}: {meal['nutri_score_reason']}",
        f"{t['calories']:g} kcal, protein {t['protein_g']:g} g, "
        f"carbs {t['carbs_g']:g} g, fat {t['fat_g']:g} g",
        "",
    ]
    for item in result["items"]:
        lines.append(f"- {item['name']}, {item['portion']['display']}: {item['calories']:g} kcal")
    lines.append("")
    lines.append("Estimates for food logging, not medical advice.")
    return "\n".join(lines)


def telegram(token, method, params=None, timeout=60):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(params or {}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)["result"]


def handle(token, msg):
    if "photo" in msg:
        # The last size in the list is the largest.
        file_path = telegram(token, "getFile", {"file_id": msg["photo"][-1]["file_id"]})["file_path"]
        with urllib.request.urlopen(
            f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=30
        ) as resp:
            photo = resp.read()
        body = {"type": "meal", "image_base64": base64.b64encode(photo).decode()}
    elif msg.get("text") and not msg["text"].startswith("/"):
        body = {"type": "text", "text": msg["text"][:2000]}
    else:
        return "Send a photo of your meal, or type what you ate, for example: 2 eggs and a slice of toast"
    try:
        return format_reply(scan(body))
    except ScanError as e:
        print(f"scan error: {e}", file=sys.stderr)
        return USER_MESSAGES.get(e.code, DEFAULT_USER_MESSAGE)


def run_bot():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN is not set. Create a bot with @BotFather in Telegram to get one.")
    nutriscan_key()
    offset = 0
    print("Bot running. Press Ctrl+C to stop.")
    while True:
        try:
            # Long polling: Telegram holds the request up to 50 s until a message arrives.
            updates = telegram(token, "getUpdates", {"offset": offset, "timeout": 50}, timeout=60)
        except (urllib.error.URLError, OSError) as e:
            print(f"getUpdates failed: {e}", file=sys.stderr)
            time.sleep(5)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            msg = update.get("message")
            if not msg:
                continue
            try:
                reply = handle(token, msg)
                telegram(token, "sendMessage", {"chat_id": msg["chat"]["id"], "text": reply})
            except (urllib.error.URLError, OSError) as e:
                print(f"Telegram call failed: {e}", file=sys.stderr)


def selftest():
    try:
        result = scan({"type": "text", "text": "2 eggs and a slice of toast"})
    except ScanError as e:
        sys.exit(f"API error {e}")
    print(format_reply(result))


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else run_bot()
