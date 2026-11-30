// Stream a meal photo scan from the NutriScan API and print each event as it arrives.
// Usage: node stream.mjs [https photo URL]
const API = "https://platform-api.nutriscan.app/v1/scans";
const SAMPLE = "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp";

const key = process.env.NUTRISCAN_KEY;
if (!key) {
  console.error("Set NUTRISCAN_KEY first. Get a free test key at https://platform.nutriscan.app");
  process.exit(1);
}
const headers = { Authorization: `Bearer ${key}`, "Content-Type": "application/json" };
const t0 = Date.now();
const log = (msg) => console.log(`${((Date.now() - t0) / 1000).toFixed(1).padStart(5)}s  ${msg}`);
const fail = (status, error) => {
  console.error(`Error ${status} ${error?.code}: ${error?.message}`);
  process.exit(1);
};
const printTotals = (scan) => {
  const t = scan.meal.totals;
  log(`scan.completed  ${scan.meal.name}, NutriScore ${scan.meal.nutri_score}`);
  console.log(`        ${t.calories} kcal, protein ${t.protein_g} g, carbs ${t.carbs_g} g, fat ${t.fat_g} g`);
};

const resp = await fetch(API, {
  method: "POST",
  headers,
  body: JSON.stringify({ type: "meal", image_url: process.argv[2] ?? SAMPLE, stream: true }),
  signal: AbortSignal.timeout(150_000), // a streamed scan can run up to 140 seconds
});

// Errors found before the scan starts (bad key, bad body, rate limit, credits) come back as plain JSON.
if (!resp.headers.get("content-type")?.startsWith("text/event-stream")) {
  const body = await resp.json().catch(() => ({}));
  fail(resp.status, body.error);
}

let id = null;
let done = false;
try {
  const decoder = new TextDecoder();
  let buffer = "";
  for await (const chunk of resp.body) {
    buffer += decoder.decode(chunk, { stream: true }).replace(/\r\n/g, "\n");
    let end;
    while ((end = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      const event = block.match(/^event: (.+)$/m)?.[1];
      const data = block.match(/^data: (.+)$/m)?.[1];
      if (!event || !data) continue; // ": ping" comment lines land here
      const payload = JSON.parse(data);
      if (event === "scan.started") {
        id = payload.id;
        log(`scan.started    ${id}`);
      } else if (event === "items.detected") {
        log(`items.detected  ${payload.dish_name}`);
        for (const item of payload.items) console.log(`        ${item.name}, ${item.portion}`);
      } else if (event === "scan.completed") {
        printTotals(payload);
        done = true;
      } else if (event === "error") {
        fail(payload.status, payload.error);
      }
    }
  }
} catch (err) {
  if (!id) throw err;
  log(`stream dropped (${err.message})`);
}

// The scan keeps running if the connection drops. Collect it by id.
if (!done) {
  if (!id) fail(0, { code: "no_scan_id", message: "The stream ended before scan.started." });
  let r, scan;
  for (let tries = 0; tries < 30; tries++) { // 30 x 5 s covers the 140 s a streamed scan can run
    await new Promise((res) => setTimeout(res, 5000));
    r = await fetch(`${API}/${id}`, { headers, signal: AbortSignal.timeout(100_000) });
    scan = await r.json().catch(() => ({}));
    if (!r.ok) fail(r.status, scan.error);
    if (scan.status !== "processing") break;
  }
  if (scan.status !== "succeeded") fail(r.status, { code: scan.error?.code ?? scan.status, message: `Scan ${id} ended as ${scan.status}.` });
  log(`fetched ${id} with GET /v1/scans/{id}`);
  printTotals(scan);
}
