import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { writeFile, rm, mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { NutriScan, NutriScanError } from "./index.js";

const KEY = "ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx";
const RESULT = { id: "scn_1", status: "succeeded", meal: { totals: { calories: 100 } }, items: [], credits_used: 0, test_mode: true };

let server;
let baseUrl;
let handler; // (req, body) => { status, headers, body } | async writer
const seen = [];

before(async () => {
  server = http.createServer((req, res) => {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", async () => {
      const body = raw ? JSON.parse(raw) : undefined;
      seen.push({ method: req.method, url: req.url, headers: req.headers, body });
      await handler(req, res, body);
    });
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});
after(() => server.close());

const json = (status, obj, headers = {}) => (req, res) => {
  res.writeHead(status, { "content-type": "application/json", ...headers });
  res.end(JSON.stringify(obj));
};
const client = (opts = {}) => new NutriScan({ apiKey: KEY, baseUrl, ...opts });
const last = () => seen[seen.length - 1];

test("throws without a key", () => {
  const saved = process.env.NUTRISCAN_KEY;
  delete process.env.NUTRISCAN_KEY;
  try {
    assert.throws(() => new NutriScan(), /NUTRISCAN_KEY/);
  } finally {
    if (saved !== undefined) process.env.NUTRISCAN_KEY = saved;
  }
});

test("text scan: type inferred, auth and idempotency headers sent", async () => {
  handler = json(200, RESULT);
  const out = await client().scan({ text: "2 eggs" });
  assert.deepEqual(out, RESULT);
  const req = last();
  assert.equal(req.method, "POST");
  assert.equal(req.url, "/v1/scans");
  assert.equal(req.headers.authorization, `Bearer ${KEY}`);
  assert.match(req.headers["idempotency-key"], /^[0-9a-f-]{36}$/);
  assert.deepEqual(req.body, { type: "text", language: "en", text: "2 eggs" });
});

test("URL image goes as image_url with type meal; caller idempotency key kept", async () => {
  handler = json(200, RESULT);
  await client().scan({ image: "https://example.com/a.jpg", idempotencyKey: "job-1", context: { meal_time: "lunch" } });
  assert.equal(last().headers["idempotency-key"], "job-1");
  assert.deepEqual(last().body, { type: "meal", language: "en", image_url: "https://example.com/a.jpg", context: { meal_time: "lunch" } });
});

test("Buffer, Uint8Array and file path go as image_base64", async () => {
  handler = json(200, RESULT);
  const bytes = Buffer.from([1, 2, 3, 4]);
  const b64 = bytes.toString("base64");

  await client().scan({ image: bytes, type: "label" });
  assert.deepEqual(last().body, { type: "label", language: "en", image_base64: b64 });

  await client().scan({ image: new Uint8Array(bytes) });
  assert.equal(last().body.image_base64, b64);

  const dir = await mkdtemp(join(tmpdir(), "nutriscan-test-"));
  const file = join(dir, "meal.jpg");
  await writeFile(file, bytes);
  try {
    await client().scan({ image: file });
    assert.equal(last().body.image_base64, b64);
    assert.equal(last().body.type, "meal");
  } finally {
    await rm(dir, { recursive: true });
  }
});

test("both or neither of image and text throws", async () => {
  await assert.rejects(client().scan({}), TypeError);
  await assert.rejects(client().scan({ text: "x", image: "https://example.com/a.jpg" }), TypeError);
});

test("4xx maps to NutriScanError without a retry", async () => {
  let calls = 0;
  handler = (req, res) => {
    calls++;
    json(402, { error: { code: "insufficient_credits", message: "Top up." } })(req, res);
  };
  await assert.rejects(client().scan({ text: "x" }), (err) => {
    assert.ok(err instanceof NutriScanError);
    assert.equal(err.status, 402);
    assert.equal(err.code, "insufficient_credits");
    assert.equal(err.retryAfter, null);
    return true;
  });
  assert.equal(calls, 1);
});

test("429 retries with the same idempotency key, then succeeds", async () => {
  const before = seen.length;
  let calls = 0;
  handler = (req, res) => {
    calls++;
    if (calls === 1) return json(429, { error: { code: "rate_limited", message: "Slow down." } }, { "retry-after": "0" })(req, res);
    json(200, RESULT)(req, res);
  };
  const out = await client().scan({ text: "x" });
  assert.equal(out.id, "scn_1");
  const tries = seen.slice(before);
  assert.equal(tries.length, 2);
  assert.equal(tries[0].headers["idempotency-key"], tries[1].headers["idempotency-key"]);
});

test("retries stop at maxRetries and the error keeps retryAfter", async () => {
  let calls = 0;
  handler = (req, res) => {
    calls++;
    json(503, { error: { code: "platform_unavailable", message: "Later." } }, { "retry-after": "0" })(req, res);
  };
  await assert.rejects(client({ maxRetries: 1 }).scan({ text: "x" }), (err) => err.code === "platform_unavailable" && err.retryAfter === 0);
  assert.equal(calls, 2);
});

test("getScan and usage use GET", async () => {
  handler = json(200, RESULT);
  await client().getScan("scn_1");
  assert.equal(last().method, "GET");
  assert.equal(last().url, "/v1/scans/scn_1");
  handler = json(200, { credits_left: 5 });
  assert.deepEqual(await client().usage(), { credits_left: 5 });
  assert.equal(last().url, "/v1/usage");
});

test("searchFoods and getFood build the URL once, encoded", async () => {
  handler = json(200, { results: [] });
  await client().searchFoods("mac & cheese", { limit: 5, country: "US" });
  assert.equal(last().method, "GET");
  assert.equal(last().url, "/v1/foods/search?q=mac+%26+cheese&limit=5&country=US");
  await client().searchFoods("apple");
  assert.equal(last().url, "/v1/foods/search?q=apple");
  handler = json(200, { id: "fd_test_apple" });
  assert.equal((await client().getFood("fd_test_apple")).id, "fd_test_apple");
  assert.equal(last().url, "/v1/foods/fd_test_apple");
});

test("stream parses events, skips pings, sends stream: true", async () => {
  handler = (req, res) => {
    res.writeHead(200, { "content-type": "text/event-stream" });
    res.write('event: scan.started\ndata: {"id":"scn_1","status":"processing"}\n\n');
    res.write(': ping\n\n');
    res.write('event: items.detected\ndata: {"id":"scn_1","dish_name":"Bowl","items":[{"name":"Tofu","portion":"100 g"}]}\n\n');
    res.end(`event: scan.completed\ndata: ${JSON.stringify(RESULT)}\n\n`);
  };
  const events = [];
  for await (const ev of client().stream({ text: "tofu bowl" })) events.push(ev);
  assert.equal(last().body.stream, true);
  assert.deepEqual(events.map((e) => e.event), ["scan.started", "items.detected", "scan.completed"]);
  assert.equal(events[1].data.items[0].name, "Tofu");
  assert.deepEqual(events[2].data, RESULT);
});

test("stream error event throws NutriScanError", async () => {
  handler = (req, res) => {
    res.writeHead(200, { "content-type": "text/event-stream" });
    res.write('event: scan.started\ndata: {"id":"scn_1","status":"processing"}\n\n');
    res.end('event: error\ndata: {"status":422,"error":{"code":"no_food_detected","message":"No food."}}\n\n');
  };
  const events = [];
  await assert.rejects(
    (async () => {
      for await (const ev of client().stream({ image: "https://example.com/a.jpg" })) events.push(ev);
    })(),
    (err) => err instanceof NutriScanError && err.status === 422 && err.code === "no_food_detected",
  );
  assert.equal(events.length, 1);
});

test("stream pre-scan error arrives as plain JSON and throws", async () => {
  handler = json(401, { error: { code: "invalid_api_key", message: "Bad key." } });
  await assert.rejects(
    (async () => {
      for await (const _ of client().stream({ text: "x" })) assert.fail("no events expected");
    })(),
    (err) => err.status === 401 && err.code === "invalid_api_key",
  );
});

test("live: text scan and usage with a test key", { skip: !process.env.NUTRISCAN_KEY && "NUTRISCAN_KEY not set" }, async () => {
  const ns = new NutriScan();
  const result = await ns.scan({ text: "150 g grilled chicken breast" });
  assert.equal(result.status, "succeeded");
  assert.match(result.id, /^scn_/);
  assert.equal(typeof result.meal.totals.calories, "number");
  if (process.env.NUTRISCAN_KEY.startsWith("ns_test_")) assert.equal(result.test_mode, true);
  const usage = await ns.usage();
  assert.equal(typeof usage.credits_left, "number");
  assert.equal(typeof usage.can_scan, "boolean");
});

test("live: food search with a test key", { skip: !process.env.NUTRISCAN_KEY && "NUTRISCAN_KEY not set" }, async (t) => {
  const ns = new NutriScan();
  let found;
  try {
    found = await ns.searchFoods("apple", { limit: 5 });
  } catch (err) {
    if (err.code === "scope_missing") return t.skip("this key has no search scope");
    throw err;
  }
  if (process.env.NUTRISCAN_KEY.startsWith("ns_test_")) assert.deepEqual(found.results.map((f) => f.id), ["fd_test_apple"]);
  if (found.results[0]) assert.equal((await ns.getFood(found.results[0].id)).name, found.results[0].name);
});
