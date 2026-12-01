import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nutriscan import NutriScan, NutriScanError  # noqa: E402

RESULT = {"id": "scn_1", "status": "succeeded", "meal": {"totals": {"calories": 515.0}}, "test_mode": True}


class Mock(BaseHTTPRequestHandler):
    replies = []  # (status, headers, body bytes), popped in order
    seen = []  # (method, path, headers, json body)

    def _handle(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        Mock.seen.append((self.command, self.path, dict(self.headers), json.loads(raw) if raw else None))
        status, headers, body = Mock.replies.pop(0)
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = _handle

    def log_message(self, *args) -> None:
        pass


def ok(obj=RESULT):
    return (200, {"Content-Type": "application/json"}, json.dumps(obj).encode())


def err(status, code, headers=None):
    body = json.dumps({"error": {"code": code, "message": "m"}}).encode()
    return (status, {"Content-Type": "application/json", **(headers or {})}, body)


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.client = NutriScan("ns_test_abc", base_url=f"http://127.0.0.1:{cls.server.server_port}")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        Mock.replies, Mock.seen = [], []

    def body(self, i=-1):
        return Mock.seen[i][3]

    def test_missing_key(self):
        old = os.environ.pop("NUTRISCAN_KEY", None)
        try:
            with self.assertRaises(ValueError):
                NutriScan()
        finally:
            if old is not None:
                os.environ["NUTRISCAN_KEY"] = old

    def test_image_path_bytes_url(self):
        Mock.replies = [ok()] * 4
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"abc")
        try:
            self.client.scan(f.name)
            self.assertEqual(self.body()["image_base64"], "YWJj")
            self.client.scan(Path(f.name))
            self.assertEqual(self.body()["image_base64"], "YWJj")
        finally:
            os.unlink(f.name)
        self.client.scan(b"abc")
        self.assertEqual(self.body()["image_base64"], "YWJj")
        self.client.scan("https://example.com/a.jpg")
        self.assertEqual(self.body()["image_url"], "https://example.com/a.jpg")
        self.assertNotIn("image_base64", self.body())

    def test_type_inference(self):
        Mock.replies = [ok(), ok(), ok()]
        self.client.scan(text="2 eggs")
        self.assertEqual(self.body()["type"], "text")
        self.client.scan(b"x")
        self.assertEqual(self.body()["type"], "meal")
        self.client.scan(b"x", type="label", language="fr", context={"meal_time": "lunch"})
        self.assertEqual(self.body(), {"type": "label", "language": "fr", "image_base64": "eA==", "context": {"meal_time": "lunch"}})

    def test_both_or_neither(self):
        with self.assertRaises(ValueError):
            self.client.scan()
        with self.assertRaises(ValueError):
            self.client.scan(b"x", text="y")

    def test_headers(self):
        Mock.replies = [ok(), ok(), ok()]
        self.client.scan(text="a", idempotency_key="job-1")
        h = Mock.seen[-1][2]
        self.assertEqual(h["Authorization"], "Bearer ns_test_abc")
        self.assertEqual(h["Idempotency-Key"], "job-1")
        self.client.scan(text="a")
        self.assertEqual(len(Mock.seen[-1][2]["Idempotency-Key"]), 36)  # fresh uuid4
        self.client.usage()
        self.assertEqual(Mock.seen[-1][:2], ("GET", "/v1/usage"))
        self.assertNotIn("Idempotency-Key", Mock.seen[-1][2])

    def test_get_scan(self):
        Mock.replies = [ok()]
        self.assertEqual(self.client.get_scan("scn_1")["id"], "scn_1")
        self.assertEqual(Mock.seen[-1][1], "/v1/scans/scn_1")

    def test_search_foods_and_get_food(self):
        Mock.replies = [ok({"results": []}), ok({"results": []}), ok({"id": "fd_test_apple"})]
        self.client.search_foods("mac & cheese", limit=5, country="US")
        self.assertEqual(Mock.seen[-1][:2], ("GET", "/v1/foods/search?q=mac+%26+cheese&limit=5&country=US"))
        self.client.search_foods("apple")
        self.assertEqual(Mock.seen[-1][1], "/v1/foods/search?q=apple")
        self.assertEqual(self.client.get_food("fd_test_apple")["id"], "fd_test_apple")
        self.assertEqual(Mock.seen[-1][:2], ("GET", "/v1/foods/fd_test_apple"))

    def test_error_mapping_no_retry(self):
        Mock.replies = [err(402, "insufficient_credits")]
        with self.assertRaises(NutriScanError) as cm:
            self.client.scan(text="a")
        e = cm.exception
        self.assertEqual((e.status, e.code, e.message, e.retry_after), (402, "insufficient_credits", "m", None))
        self.assertEqual(len(Mock.seen), 1)

    def test_retry_then_success_reuses_key(self):
        Mock.replies = [err(429, "rate_limited", {"Retry-After": "0"}), ok()]
        self.assertEqual(self.client.scan(text="a")["id"], "scn_1")
        self.assertEqual(len(Mock.seen), 2)
        self.assertEqual(Mock.seen[0][2]["Idempotency-Key"], Mock.seen[1][2]["Idempotency-Key"])

    def test_retries_run_out(self):
        Mock.replies = [err(409, "idempotency_in_progress", {"Retry-After": "0"})] * 3
        with self.assertRaises(NutriScanError) as cm:
            self.client.scan(text="a")
        self.assertEqual((cm.exception.code, cm.exception.retry_after), ("idempotency_in_progress", 0))
        self.assertEqual(len(Mock.seen), 3)  # first try + max_retries=2

    def test_stream(self):
        sse = (
            'event: scan.started\ndata: {"id":"scn_1","status":"processing"}\n\n'
            ": ping\n\n"
            'event: items.detected\ndata: {"id":"scn_1","items":[{"name":"Tofu","portion":"100 g"}]}\n\n'
            "event: scan.completed\ndata: " + json.dumps(RESULT) + "\n\n"
        )
        Mock.replies = [(200, {"Content-Type": "text/event-stream"}, sse.encode())]
        events = list(self.client.stream(text="tofu"))
        self.assertEqual([e["event"] for e in events], ["scan.started", "items.detected", "scan.completed"])
        self.assertEqual(events[2]["data"], RESULT)
        self.assertIs(self.body()["stream"], True)

    def test_stream_error_event(self):
        sse = (
            'event: scan.started\ndata: {"id":"scn_1"}\n\n'
            'event: error\ndata: {"status": 422, "error": {"code": "no_food_detected", "message": "m"}}\n\n'
        )
        Mock.replies = [(200, {"Content-Type": "text/event-stream"}, sse.encode())]
        seen = []
        with self.assertRaises(NutriScanError) as cm:
            for ev in self.client.stream(b"x"):
                seen.append(ev["event"])
        self.assertEqual(seen, ["scan.started"])
        self.assertEqual((cm.exception.status, cm.exception.code), (422, "no_food_detected"))

    def test_stream_plain_json_error(self):
        Mock.replies = [err(401, "invalid_api_key")]
        with self.assertRaises(NutriScanError) as cm:
            list(self.client.stream(text="a"))
        self.assertEqual(cm.exception.code, "invalid_api_key")


@unittest.skipUnless(os.environ.get("NUTRISCAN_KEY"), "set NUTRISCAN_KEY to run live tests")
class LiveTests(unittest.TestCase):
    def test_text_scan_and_usage(self):
        client = NutriScan()
        result = client.scan(text="150 g grilled chicken breast")
        self.assertIn("meal", result)
        if os.environ["NUTRISCAN_KEY"].startswith("ns_test_"):
            self.assertIs(result["test_mode"], True)
        self.assertIn("credits_left", client.usage())

    def test_food_search(self):
        client = NutriScan()
        try:
            found = client.search_foods("apple", limit=5)
        except NutriScanError as e:
            if e.code == "scope_missing":
                self.skipTest("this key has no search scope")
            raise
        if os.environ["NUTRISCAN_KEY"].startswith("ns_test_"):
            self.assertEqual([f["id"] for f in found["results"]], ["fd_test_apple"])
        for food in found["results"][:1]:
            self.assertEqual(client.get_food(food["id"])["name"], food["name"])


if __name__ == "__main__":
    unittest.main()
