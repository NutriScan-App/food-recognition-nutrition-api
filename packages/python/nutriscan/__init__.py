"""Python client for the NutriScan food recognition and nutrition API.

Docs: https://nutriscan.app/api/docs/quickstart
"""

import base64
import json
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, Iterator, Optional, Union

__version__ = "0.2.0"
__all__ = ["NutriScan", "NutriScanError"]

ImageInput = Union[str, Path, bytes]

# Retry rules from https://nutriscan.app/api/docs/errors
_RETRY_STATUS = {429, 500, 503}
_MAX_WAIT = 60


class NutriScanError(Exception):
    """An error answer from the API, or an `error` event in a stream."""

    def __init__(
        self,
        status: Optional[int],
        code: str,
        message: str,
        retry_after: Optional[int] = None,
    ) -> None:
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.retry_after = retry_after


class NutriScan:
    """Client for https://platform-api.nutriscan.app.

    The key comes from `api_key` or the NUTRISCAN_KEY environment variable.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = "https://platform-api.nutriscan.app",
        timeout: float = 100,
        max_retries: int = 2,
    ) -> None:
        key = api_key or os.environ.get("NUTRISCAN_KEY")
        if not key:
            raise ValueError(
                "No API key. Pass api_key or set NUTRISCAN_KEY. "
                "Every new account at https://platform.nutriscan.app comes with a free test key."
            )
        self.api_key = key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

    # Public API

    def scan(
        self,
        image: Optional[ImageInput] = None,
        *,
        text: Optional[str] = None,
        type: Optional[str] = None,
        language: str = "en",
        context: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run one scan and return the result as a dict."""
        body = _build_body(image, text, type, language, context)
        with self._send("POST", "/v1/scans", body, idempotency_key or str(uuid.uuid4())) as resp:
            return _read_json(resp)

    def stream(
        self,
        image: Optional[ImageInput] = None,
        *,
        text: Optional[str] = None,
        type: Optional[str] = None,
        language: str = "en",
        context: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> Iterator[Dict[str, Any]]:
        """Run one scan with "stream": true and yield {"event", "data"} dicts.

        Raises NutriScanError on an `error` event. Errors found before the scan
        starts arrive as plain JSON and raise before the first event.
        """
        body = _build_body(image, text, type, language, context)
        body["stream"] = True
        key = idempotency_key or str(uuid.uuid4())
        # a streamed scan can run up to 140 seconds
        with self._send("POST", "/v1/scans", body, key, timeout=max(self.timeout, 150)) as resp:
            if not resp.headers.get("Content-Type", "").startswith("text/event-stream"):
                yield {"event": "scan.completed", "data": _read_json(resp)}
                return
            event: Optional[str] = None
            data_lines = []
            for raw in resp:
                line = raw.decode("utf-8").rstrip("\r\n")
                if line.startswith(":"):
                    continue  # ": ping" keeps the connection open
                if line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data_lines.append(line[5:].lstrip(" "))
                elif line == "" and event and data_lines:
                    data = json.loads("\n".join(data_lines))
                    if event == "error":
                        err = data.get("error") or {}
                        raise NutriScanError(
                            data.get("status"), err.get("code", "unknown"), err.get("message", "")
                        )
                    yield {"event": event, "data": data}
                    event, data_lines = None, []

    def get_scan(self, scan_id: str) -> Dict[str, Any]:
        """Fetch a past scan by its id."""
        with self._send("GET", f"/v1/scans/{scan_id}") as resp:
            return _read_json(resp)

    def search_foods(
        self, query: str, *, limit: Optional[int] = None, country: Optional[str] = None
    ) -> Dict[str, Any]:
        """Find foods by name. The foods are under "results", best match first.

        The key needs the search scope. A live key spends 3 credits per answered search.
        """
        params: Dict[str, Any] = {"q": query}
        if limit is not None:
            params["limit"] = limit
        if country:
            params["country"] = country
        with self._send("GET", "/v1/foods/search?" + urllib.parse.urlencode(params)) as resp:
            return _read_json(resp)

    def get_food(self, food_id: str) -> Dict[str, Any]:
        """Fetch one food by the id from search_foods. A live key spends 1 credit."""
        with self._send("GET", "/v1/foods/" + urllib.parse.quote(food_id, safe="")) as resp:
            return _read_json(resp)

    def usage(self) -> Dict[str, Any]:
        """Return the account's credit numbers."""
        with self._send("GET", "/v1/usage") as resp:
            return _read_json(resp)

    # Transport

    def _send(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "User-Agent": f"nutriscan-python/{__version__}",
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key  # same key on every retry

        attempt = 0
        while True:
            req = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
            try:
                return urllib.request.urlopen(req, timeout=timeout or self.timeout)
            except urllib.error.HTTPError as e:
                err = _to_error(e)
                retryable = err.status in _RETRY_STATUS or err.code == "idempotency_in_progress"
                if not retryable or attempt >= self.max_retries:
                    raise err from None
                wait = err.retry_after if err.retry_after is not None else 2 ** attempt + random.random()
            except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
                if attempt >= self.max_retries:
                    raise NutriScanError(None, "connection_error", str(e)) from e
                wait = 2 ** attempt + random.random()
            time.sleep(min(wait, _MAX_WAIT))
            attempt += 1


def _build_body(
    image: Optional[ImageInput],
    text: Optional[str],
    type: Optional[str],
    language: str,
    context: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    if (image is None) == (text is None):
        raise ValueError("Pass exactly one of image or text.")
    body: Dict[str, Any] = {"type": type or ("text" if text is not None else "meal"), "language": language}
    if text is not None:
        body["text"] = text
    elif isinstance(image, bytes):
        body["image_base64"] = base64.b64encode(image).decode()
    elif isinstance(image, str) and image.startswith("https://"):
        body["image_url"] = image
    elif isinstance(image, str) and image.startswith("http://"):
        raise ValueError("image URLs must use https.")
    else:
        body["image_base64"] = base64.b64encode(Path(image).read_bytes()).decode()  # type: ignore[arg-type]
    if context:
        body["context"] = context
    return body


def _read_json(resp: Any) -> Dict[str, Any]:
    return json.loads(resp.read().decode("utf-8"))


def _to_error(e: urllib.error.HTTPError) -> NutriScanError:
    try:
        err = json.loads(e.read().decode("utf-8"))["error"]
        code, message = err.get("code", "unknown"), err.get("message", "")
    except (ValueError, KeyError, TypeError, AttributeError):
        code, message = "unknown", e.reason or ""
    finally:
        e.close()
    retry_after = e.headers.get("Retry-After") if e.headers else None
    return NutriScanError(
        e.code, code, str(message), int(retry_after) if retry_after and retry_after.isdigit() else None
    )
