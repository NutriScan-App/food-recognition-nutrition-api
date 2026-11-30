// A one-file web app: pick a meal photo, scan it with the NutriScan API, see calories and macros.
// Usage: node server.mjs            (serves on PORT or 3000)
//        node server.mjs --selftest (starts on a random port, scans the sample photo, exits)
// The API key stays on this server. The browser only talks to /scan.
import { createServer } from "node:http";

const API = "https://platform-api.nutriscan.app/v1/scans";
const SAMPLE = "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp";
const MAX_BYTES = 10 * 1024 * 1024; // the API takes images up to 10 MB
const TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

const key = process.env.NUTRISCAN_KEY;
if (!key) {
  console.error("Set NUTRISCAN_KEY first. Get a free test key at https://platform.nutriscan.app");
  process.exit(1);
}

const PAGE = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meal photo scan</title>
<style>
  :root { color-scheme: light dark; --bg: #f4f4f1; --card: #ffffff; --soft: #ebebe6; --text: #1c1c1a; --muted: #66665f; --accent: #2f6b3a; --on-accent: #ffffff; --bad: #9b2c2c; }
  @media (prefers-color-scheme: dark) {
    :root { --bg: #151514; --card: #22221f; --soft: #2e2e2a; --text: #ecece6; --muted: #a3a39a; --accent: #8fd19e; --on-accent: #10210f; --bad: #f2a2a2; }
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--text); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
  main { max-width: 520px; margin: 0 auto; padding: 32px 16px; }
  h1 { font-size: 1.5rem; margin: 0 0 4px; }
  p { margin: 0 0 16px; color: var(--muted); }
  .card { background: var(--card); border-radius: 16px; padding: 16px; margin-bottom: 16px; }
  input[type=file] { width: 100%; padding: 12px; background: var(--soft); border-radius: 12px; color: var(--text); }
  img { display: block; width: 100%; max-height: 320px; object-fit: cover; border-radius: 12px; margin-top: 12px; }
  button { width: 100%; margin-top: 12px; padding: 14px; border: 0; border-radius: 12px; background: var(--accent); color: var(--on-accent); font: inherit; font-weight: 600; cursor: pointer; }
  button:disabled { opacity: 0.5; cursor: default; }
  .dish { font-size: 1.25rem; font-weight: 600; margin: 0; }
  .grade { display: inline-block; margin: 8px 0; padding: 2px 10px; border-radius: 8px; background: var(--soft); font-weight: 600; }
  .kcal { font-size: 2rem; font-weight: 700; margin: 4px 0 12px; }
  .macros { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 12px; }
  .macros div { background: var(--soft); border-radius: 10px; padding: 8px; text-align: center; }
  .macros span { display: block; font-size: 0.85rem; color: var(--muted); }
  ul { list-style: none; margin: 0; padding: 0; }
  li { display: flex; justify-content: space-between; gap: 12px; padding: 8px 12px; border-radius: 10px; }
  li:nth-child(odd) { background: var(--soft); }
  li span { color: var(--muted); white-space: nowrap; }
  .error { color: var(--bad); }
  [hidden] { display: none; }
</style>
</head>
<body>
<main>
  <h1>Meal photo scan</h1>
  <p>Pick a JPEG, PNG or WebP photo of a meal, up to 10 MB.</p>
  <div class="card">
    <input id="file" type="file" accept="image/jpeg,image/png,image/webp">
    <img id="preview" alt="Selected meal photo" hidden>
    <button id="scan" disabled>Scan</button>
  </div>
  <div class="card" id="result" hidden aria-live="polite"></div>
</main>
<script>
  const file = document.getElementById("file");
  const preview = document.getElementById("preview");
  const scanBtn = document.getElementById("scan");
  const result = document.getElementById("result");

  file.addEventListener("change", () => {
    const f = file.files[0];
    scanBtn.disabled = !f;
    preview.hidden = !f;
    if (f) preview.src = URL.createObjectURL(f);
  });

  function el(tag, text, cls) {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  }

  scanBtn.addEventListener("click", async () => {
    const f = file.files[0];
    scanBtn.disabled = true;
    scanBtn.textContent = "Scanning, this can take a minute";
    result.hidden = false;
    result.replaceChildren(el("p", "Scanning the photo."));
    try {
      const resp = await fetch("/scan", { method: "POST", headers: { "Content-Type": f.type }, body: f });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.error ? data.error.message + " (" + data.error.code + ")" : "Scan failed");
      const m = data.meal, t = m.totals;
      const macros = el("div", undefined, "macros");
      for (const [label, v] of [["Protein", t.protein_g], ["Carbs", t.carbs_g], ["Fat", t.fat_g]]) {
        const d = el("div", v + " g");
        d.append(el("span", label));
        macros.append(d);
      }
      const list = el("ul");
      for (const it of data.items) {
        const li = el("li", it.name);
        li.append(el("span", it.portion.display + ", " + it.calories + " kcal"));
        list.append(li);
      }
      result.replaceChildren(
        el("p", m.name, "dish"),
        el("div", "NutriScore " + m.nutri_score, "grade"),
        el("p", m.nutri_score_reason),
        el("div", t.calories + " kcal", "kcal"),
        macros,
        list,
      );
      if (data.test_mode) result.append(el("p", "Test key: this is the fixed sample result."));
    } catch (err) {
      result.replaceChildren(el("p", err.message, "error"));
    } finally {
      scanBtn.disabled = false;
      scanBtn.textContent = "Scan";
    }
  });
</script>
</body>
</html>`;

function sendJson(res, status, body) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify(body));
}

async function handleScan(req, res) {
  const type = (req.headers["content-type"] || "").split(";")[0].trim().toLowerCase();
  if (!TYPES.has(type)) {
    return sendJson(res, 415, { error: { code: "unsupported_type", message: "Send a JPEG, PNG or WebP photo." } });
  }
  if (Number(req.headers["content-length"]) > MAX_BYTES) {
    return sendJson(res, 413, { error: { code: "request_too_large", message: "The photo is over 10 MB." } });
  }
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BYTES) {
      // ponytail: stop reading and answer; the browser drops the rest of the upload
      return sendJson(res, 413, { error: { code: "request_too_large", message: "The photo is over 10 MB." } });
    }
    chunks.push(chunk);
  }
  try {
    const api = await fetch(API, {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ type: "meal", image_base64: Buffer.concat(chunks).toString("base64") }),
      signal: AbortSignal.timeout(100_000), // a scan can take up to 95 seconds
    });
    const body = await api.json().catch(() => ({ error: { code: "bad_gateway", message: "NutriScan sent no JSON." } }));
    if (!api.ok) console.error(`NutriScan error ${api.status} ${body.error?.code}: ${body.error?.message}`);
    sendJson(res, api.status, body);
  } catch (err) {
    console.error(`NutriScan request failed: ${err.message}`);
    sendJson(res, 502, { error: { code: "upstream_failed", message: err.message } });
  }
}

const server = createServer((req, res) => {
  if (req.method === "GET" && req.url === "/") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(PAGE);
  }
  if (req.method === "POST" && req.url === "/scan") return handleScan(req, res);
  sendJson(res, 404, { error: { code: "not_found", message: "Try GET / or POST /scan." } });
});

if (process.argv.includes("--selftest")) {
  server.listen(0, "127.0.0.1", async () => {
    const base = `http://127.0.0.1:${server.address().port}`;
    let ok = false;
    try {
      const page = await (await fetch(`${base}/`)).text();
      if (!page.includes('type="file"')) throw new Error("GET / did not return the page");
      const photo = Buffer.from(await (await fetch(SAMPLE)).arrayBuffer());
      const resp = await fetch(`${base}/scan`, { method: "POST", headers: { "Content-Type": "image/webp" }, body: photo });
      const data = await resp.json();
      if (!resp.ok) throw new Error(`/scan returned ${resp.status} ${data.error?.code}: ${data.error?.message}`);
      if (typeof data.meal?.totals?.calories !== "number") throw new Error("reply has no meal.totals.calories");
      console.log(`selftest ok: GET / served the page, POST /scan returned ${data.meal.name}, ${data.meal.totals.calories} kcal`);
      ok = true;
    } catch (err) {
      console.error(`selftest failed: ${err.message}`);
    }
    server.close();
    process.exit(ok ? 0 : 1);
  });
} else {
  const port = Number(process.env.PORT) || 3000;
  server.listen(port, () => console.log(`Open http://localhost:${port}`));
}
