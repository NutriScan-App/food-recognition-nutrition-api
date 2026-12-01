// NutriScan API client for Node 18+. Docs: https://nutriscan.app/api/docs/quickstart
import { readFile } from "node:fs/promises";
import { randomUUID } from "node:crypto";

const MAX_RETRY_WAIT_S = 60;
const STREAM_TIMEOUT_MS = 150_000; // a streamed scan can run up to 140 seconds

export class NutriScanError extends Error {
  constructor(message, { status = null, code = null, retryAfter = null } = {}) {
    super(message);
    this.name = "NutriScanError";
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
  }
}

// errors.md, "Which errors should you retry?": 429, 500, 503 and 409 idempotency_in_progress.
function shouldRetry(status, code) {
  return status === 429 || status === 500 || status === 503 || (status === 409 && code === "idempotency_in_progress");
}

function parseRetryAfter(header) {
  if (header == null || header === "") return null;
  const n = Number(header);
  return Number.isFinite(n) && n >= 0 ? n : null;
}

const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));

async function toErrorFromResponse(resp) {
  let body = null;
  try {
    body = await resp.json();
  } catch {
    // not JSON, keep the status
  }
  const code = body?.error?.code ?? null;
  const message = body?.error?.message ?? `HTTP ${resp.status}`;
  return new NutriScanError(code ? `${code}: ${message}` : message, {
    status: resp.status,
    code,
    retryAfter: parseRetryAfter(resp.headers.get("retry-after")),
  });
}

async function imageField(image) {
  if (typeof image === "string") {
    if (image.startsWith("https://")) return { image_url: image };
    return { image_base64: (await readFile(image)).toString("base64") };
  }
  if (image instanceof Uint8Array) return { image_base64: Buffer.from(image).toString("base64") }; // Buffer is a Uint8Array
  throw new TypeError("image must be a file path, an https:// URL, a Buffer or a Uint8Array");
}

export class NutriScan {
  constructor({ apiKey, baseUrl = "https://platform-api.nutriscan.app", timeout = 100_000, maxRetries = 2 } = {}) {
    this.apiKey = apiKey ?? process.env.NUTRISCAN_KEY;
    if (!this.apiKey) {
      throw new Error(
        "No NutriScan API key. Pass { apiKey } or set NUTRISCAN_KEY. Get a free test key at https://platform.nutriscan.app",
      );
    }
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.timeout = timeout;
    this.maxRetries = maxRetries;
  }

  // Sends one request with retries and returns the 2xx Response. Throws NutriScanError otherwise.
  async _request(method, path, { body, idempotencyKey, timeout = this.timeout } = {}) {
    const headers = { Authorization: `Bearer ${this.apiKey}` };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    const payload = body === undefined ? undefined : JSON.stringify(body);

    for (let attempt = 0; ; attempt++) {
      let resp;
      try {
        resp = await fetch(this.baseUrl + path, { method, headers, body: payload, signal: AbortSignal.timeout(timeout) });
      } catch (err) {
        // fetch throws TypeError on network failures; a timeout (TimeoutError) is not retried.
        if (err?.name === "TypeError" && attempt < this.maxRetries) {
          await sleep(Math.min(2 ** attempt, MAX_RETRY_WAIT_S));
          continue;
        }
        throw err;
      }
      if (resp.ok) return resp;
      const err = await toErrorFromResponse(resp);
      if (attempt < this.maxRetries && shouldRetry(err.status, err.code)) {
        await sleep(Math.min(err.retryAfter ?? 2 ** attempt, MAX_RETRY_WAIT_S));
        continue;
      }
      throw err;
    }
  }

  async _scanBody({ image, text, type, language = "en", context } = {}) {
    const hasImage = image !== undefined && image !== null;
    const hasText = text !== undefined && text !== null;
    if (hasImage === hasText) throw new TypeError("Pass exactly one of image or text");
    const body = { type: type ?? (hasText ? "text" : "meal"), language };
    if (hasText) body.text = text;
    else Object.assign(body, await imageField(image));
    if (context !== undefined) body.context = context;
    return body;
  }

  async scan(options = {}) {
    const body = await this._scanBody(options);
    const resp = await this._request("POST", "/v1/scans", {
      body,
      idempotencyKey: options.idempotencyKey ?? randomUUID(),
    });
    return resp.json();
  }

  async *stream(options = {}) {
    const body = { ...(await this._scanBody(options)), stream: true };
    const resp = await this._request("POST", "/v1/scans", {
      body,
      idempotencyKey: options.idempotencyKey ?? randomUUID(),
      timeout: Math.max(this.timeout, STREAM_TIMEOUT_MS),
    });
    // Errors before the scan starts come back as plain JSON, already thrown by _request.
    // A 2xx JSON answer (no stream) is yielded as one scan.completed event.
    if (!resp.headers.get("content-type")?.startsWith("text/event-stream")) {
      yield { event: "scan.completed", data: await resp.json() };
      return;
    }

    const decoder = new TextDecoder();
    let buffer = "";
    for await (const chunk of resp.body) {
      buffer += decoder.decode(chunk, { stream: true }).replace(/\r\n/g, "\n");
      let end;
      while ((end = buffer.indexOf("\n\n")) !== -1) {
        const block = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        const ev = parseBlock(block);
        if (!ev) continue; // ": ping" comments and empty blocks
        if (ev.event === "error") {
          throw new NutriScanError(`${ev.data?.error?.code}: ${ev.data?.error?.message}`, {
            status: ev.data?.status ?? null,
            code: ev.data?.error?.code ?? null,
          });
        }
        yield ev;
      }
    }
  }

  async getScan(id) {
    const resp = await this._request("GET", `/v1/scans/${encodeURIComponent(id)}`);
    return resp.json();
  }

  // Foods by name, best match first, under "results". The key needs the search scope.
  async searchFoods(query, { limit, country } = {}) {
    const params = new URLSearchParams({ q: query });
    if (limit !== undefined) params.set("limit", String(limit));
    if (country) params.set("country", country);
    const resp = await this._request("GET", `/v1/foods/search?${params}`);
    return resp.json();
  }

  async getFood(id) {
    const resp = await this._request("GET", `/v1/foods/${encodeURIComponent(id)}`);
    return resp.json();
  }

  async usage() {
    const resp = await this._request("GET", "/v1/usage");
    return resp.json();
  }
}

function parseBlock(block) {
  let event = null;
  const data = [];
  for (const line of block.split("\n")) {
    if (line.startsWith(":")) continue;
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data.push(line.slice(5).replace(/^ /, ""));
  }
  if (!event || data.length === 0) return null;
  return { event, data: JSON.parse(data.join("\n")) };
}

export default NutriScan;
