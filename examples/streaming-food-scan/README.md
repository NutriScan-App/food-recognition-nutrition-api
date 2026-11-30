# Streaming a food scan: show items while the scan runs

`stream.mjs` (Node 18+) and `stream.py` (Python 3.9+, standard library) send a meal photo scan with `"stream": true` and print each server-sent event as it arrives, with the seconds since the request started. Both do the same thing.

## Run it

```bash
export NUTRISCAN_KEY=ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
node examples/streaming-food-scan/stream.mjs
python3 examples/streaming-food-scan/stream.py https://example.com/lunch.jpg
```

Output of `node examples/streaming-food-scan/stream.mjs` with a test key:

```text
  5.9s  scan.started    scn_azlFCBIRLHN4PQFA3IFYGnlU
  5.9s  scan.completed  Grilled chicken with rice and salad, NutriScore B
        515 kcal, protein 51.9 g, carbs 47.7 g, fat 11.1 g
```

A test key returns the fixed sample result. In our runs it answered after about 6 seconds with `scan.started` and `scan.completed` together and sent no `items.detected` event. With a live key, `items.detected` arrives after about 10 to 15 seconds and prints the dish name and one `name, portion` line per item.

## How it works

- Errors found before the scan starts (bad key, bad body, rate limit, too few credits) come back as plain JSON with a status code. The scripts check `Content-Type` before reading events and print `error.code` and `error.message`.
- `items.detected` is a first look. The final result in `scan.completed` can rename, add or drop items.
- An `error` event (for example `422 no_food_detected`) replaces `scan.completed`. The scripts print it and exit 1. Lines starting with `:` are pings and get skipped.
- If the connection drops after `scan.started`, the scan keeps running. The scripts keep its id and poll `GET /v1/scans/{id}` every 5 seconds until it is done.
- The HTTP timeout is 150 seconds, because a streamed scan can run up to 140. It uses the same credits as a normal call.

## Docs

- Streaming: https://nutriscan.app/api/docs/streaming
- Fetch a past scan: https://nutriscan.app/api/docs/scans
- Limits: https://nutriscan.app/api/docs/limits
