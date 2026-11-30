# Food logging API: a Telegram bot that logs meals from photos

`bot.py` is a Telegram bot. Send it a food photo or type what you ate, and it replies with the dish, its NutriScore, calories, macros and the item list from the NutriScan API. Python 3.9+, standard library only, no Telegram library.

## Run it

Get a bot token: open Telegram, message @BotFather, send `/newbot` and follow the prompts.
It replies with a token like `123456:ABC...`.

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
export TELEGRAM_BOT_TOKEN=123456:ABC...
python3 examples/food-logging-api-telegram-bot/bot.py
```

To check the NutriScan side without Telegram (for CI, for example), run the self test. It needs only `NUTRISCAN_KEY`, makes one text scan and prints the reply the bot would send:

```bash
python3 examples/food-logging-api-telegram-bot/bot.py --selftest
```

Output with a test key. A test key returns this fixed sample whatever photo or text you send:

```text
Grilled chicken with rice and salad
NutriScore B: Lean protein and vegetables balance the rice; moderate sodium from the marinade.
515 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g

- Grilled chicken breast, 150 g: 248 kcal
- Steamed white rice, 1 cup (158 g): 205 kcal
- Green salad with olive oil, 80 g: 62 kcal

Estimates for food logging, not medical advice.
```

## How it works

- Long polling with `getUpdates`, so the bot needs no public URL or webhook.
- For a photo, the bot downloads the largest size from Telegram and sends it as `image_base64`. A text message goes as a text scan.
- Scans retry `429`, `500`, `503` and dropped connections up to 3 times with one `Idempotency-Key`, so a retry uses credits once.
- On any other API error the bot logs `error.code` and replies with a neutral message from the errors page, such as "Scanning is paused, try again soon." for `402`.
- `format_reply(result)` is a pure function from the result JSON to the reply text. Change the reply there.
- Both keys stay on the machine that runs the bot. Never put a NutriScan key in a client app.

## Docs

- Food logging API: https://nutriscan.app/api/food-logging-api
- Create a scan: https://nutriscan.app/api/docs/scans
- Errors and what to show your users: https://nutriscan.app/api/docs/errors
- Authentication (why keys stay on your server): https://nutriscan.app/api/docs/authentication
