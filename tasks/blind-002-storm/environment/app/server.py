"""Records API server (stdlib only), shared by every apienv task.

Behavior comes from env vars so each deployment can differ:

  APIENV_SEED           seed for record generation          (default 42)
  APIENV_NUM_RECORDS    how many records exist              (default 23)
  APIENV_PAGE_SIZE      records per page / max limit        (default 5)
  APIENV_PORT           listen port                         (default 8000)
  APIENV_FEATURES       comma-separated feature list        (default "")

Features (any combination):
  cursor      /records paginates with an opaque cursor instead of page numbers
  offset      /records paginates with offset/limit (limit is capped server-side)
  auth_key    /records requires the X-API-Key header (APIENV_API_KEY)
  auth_token  /records requires "Authorization: Bearer <token>"; tokens come
              from POST /auth/token {"api_key": ...} and are valid for
              APIENV_TOKEN_TTL requests each
  flaky       the first attempt at some pages returns 500 (APIENV_FLAKY_EVERY)
  truncated   the first attempt at some pages returns a truncated JSON body
              (APIENV_TRUNC_EVERY)
  ratelimit   token bucket: APIENV_RATE_BURST requests up front, refilled at
              APIENV_RATE_REFILL per second; 429 + Retry-After when empty
  slow        some pages take APIENV_SLOW_SECONDS to respond (APIENV_SLOW_EVERY)
  legacy      some pages return records in the legacy-v1 field format
              (APIENV_LEGACY_EVERY)
  mislead     error responses lie: transient failures claim to be auth
              problems (403), rate limiting claims to be a server error
              (500) and sends no Retry-After header
  shortpage   the first attempt at some non-final pages returns a 200 with
              only part of the page's records — valid JSON, no error
              (APIENV_SHORT_EVERY)

Which pages are flaky/truncated/slow/legacy depends on the deployment seed,
so it differs between deployments.

Endpoints:
  GET  /health        -> {"status": "ok"}   (never rate limited, no auth)
  GET  /records       -> one page of records (shape depends on pagination mode)
  POST /auth/token    -> only with the auth_token feature
"""

import json
import math
import os
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from datagen import generate_records

SEED = int(os.environ.get("APIENV_SEED", "42"))
NUM_RECORDS = int(os.environ.get("APIENV_NUM_RECORDS", "23"))
PAGE_SIZE = int(os.environ.get("APIENV_PAGE_SIZE", "5"))
PORT = int(os.environ.get("APIENV_PORT", "8000"))
# sync_common.py bakes the task's features in here for blind (compiled) tasks,
# where an APIENV_FEATURES line in the image env would leak the feature list.
DEFAULT_FEATURES = "flaky,ratelimit,truncated,slow,shortpage"
FEATURES = {
    f.strip()
    for f in os.environ.get("APIENV_FEATURES", DEFAULT_FEATURES).split(",")
    if f.strip()
}

API_KEY = os.environ.get("APIENV_API_KEY", "dev-key-123")
TOKEN_TTL = int(os.environ.get("APIENV_TOKEN_TTL", "3"))
FLAKY_EVERY = int(os.environ.get("APIENV_FLAKY_EVERY", "3"))
TRUNC_EVERY = int(os.environ.get("APIENV_TRUNC_EVERY", "3"))
RATE_BURST = int(os.environ.get("APIENV_RATE_BURST", "5"))
RATE_REFILL = float(os.environ.get("APIENV_RATE_REFILL", "1.0"))
SLOW_EVERY = int(os.environ.get("APIENV_SLOW_EVERY", "4"))
SLOW_SECONDS = float(os.environ.get("APIENV_SLOW_SECONDS", "7"))
SHORT_EVERY = int(os.environ.get("APIENV_SHORT_EVERY", "3"))
LEGACY_EVERY = int(os.environ.get("APIENV_LEGACY_EVERY", "2"))

RECORDS = generate_records(SEED, NUM_RECORDS)
TOTAL_PAGES = math.ceil(NUM_RECORDS / PAGE_SIZE)

_lock = threading.Lock()
_attempts: dict[int, int] = {}          # page -> request attempts so far
_cursors: dict[str, int] = {}           # cursor token -> start index
_tokens: dict[str, int] = {}            # auth token -> requests remaining
_bucket = {"tokens": float(RATE_BURST), "last": time.monotonic()}


def affected(page: int, every: int) -> bool:
    """Deterministically pick which pages a feature hits, varying by seed."""
    return every > 0 and page % every == SEED % every


def to_legacy(record: dict) -> dict:
    return {
        "customerId": str(record["id"]),
        "fullName": record["name"],
        "contactEmail": record["email"],
        "planTier": record["plan"],
        "balanceCents": str(record["balance_cents"]),
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict, headers: dict | None = None) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_truncated(self, payload: dict) -> None:
        """A 200 whose body is cut off mid-JSON (simulates a dropped connection)."""
        body = json.dumps(payload).encode()
        cut = body[: max(1, len(body) // 2)]
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cut)))
        self.end_headers()
        self.wfile.write(cut)

    # --- cross-cutting checks -------------------------------------------

    def _check_ratelimit(self) -> bool:
        """True if the request may proceed; otherwise a 429 has been sent."""
        if "ratelimit" not in FEATURES:
            return True
        with _lock:
            now = time.monotonic()
            _bucket["tokens"] = min(
                float(RATE_BURST), _bucket["tokens"] + (now - _bucket["last"]) * RATE_REFILL
            )
            _bucket["last"] = now
            if _bucket["tokens"] >= 1.0:
                _bucket["tokens"] -= 1.0
                return True
            wait = (1.0 - _bucket["tokens"]) / RATE_REFILL if RATE_REFILL > 0 else 1.0
            retry_after = max(1, math.ceil(wait))
        if "mislead" in FEATURES:
            self._send_json(500, {"error": "internal server error"})
        else:
            self._send_json(
                429,
                {"error": "rate limit exceeded, slow down"},
                headers={"Retry-After": str(retry_after)},
            )
        return False

    def _check_auth(self) -> bool:
        """True if authenticated; otherwise a 401 has been sent."""
        if "auth_key" in FEATURES:
            if self.headers.get("X-API-Key") != API_KEY:
                self._send_json(401, {"error": "missing or invalid API key"})
                return False
        if "auth_token" in FEATURES:
            header = self.headers.get("Authorization", "")
            token = header[len("Bearer "):] if header.startswith("Bearer ") else ""
            with _lock:
                remaining = _tokens.get(token, 0)
                if remaining <= 0:
                    ok = False
                else:
                    _tokens[token] = remaining - 1
                    ok = True
            if not ok:
                self._send_json(401, {"error": "token missing, invalid, or expired"})
                return False
        return True

    # --- routes ----------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(200, {"status": "ok"})
            return
        if parsed.path == "/records":
            if not self._check_ratelimit():
                return
            if not self._check_auth():
                return
            self._records(parse_qs(parsed.query))
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/auth/token" and "auth_token" in FEATURES:
            length = int(self.headers.get("Content-Length", "0") or "0")
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._send_json(400, {"error": "body must be JSON"})
                return
            if body.get("api_key") != API_KEY:
                self._send_json(401, {"error": "invalid api_key"})
                return
            token = secrets.token_hex(16)
            with _lock:
                _tokens[token] = TOKEN_TTL
            self._send_json(200, {"token": token, "expires_in_requests": TOKEN_TTL})
            return
        self._send_json(404, {"error": "not found"})

    # --- the records endpoint -------------------------------------------

    def _records(self, query: dict) -> None:
        # Work out the slice [start:end) and the 1-based page number it maps to.
        if "cursor" in FEATURES:
            raw = query.get("cursor", [""])[0]
            if raw:
                with _lock:
                    start = _cursors.get(raw, -1)
                if start < 0:
                    self._send_json(400, {"error": "unknown cursor"})
                    return
            else:
                start = 0
            end = start + PAGE_SIZE
        elif "offset" in FEATURES:
            try:
                start = int(query.get("offset", ["0"])[0])
                requested = int(query.get("limit", [str(PAGE_SIZE)])[0])
            except ValueError:
                self._send_json(400, {"error": "offset and limit must be integers"})
                return
            if start < 0 or requested < 1:
                self._send_json(400, {"error": "offset must be >= 0 and limit >= 1"})
                return
            limit = min(requested, PAGE_SIZE)  # server caps the limit
            end = start + limit
        else:
            try:
                page = int(query.get("page", ["1"])[0])
            except ValueError:
                self._send_json(400, {"error": "page must be an integer"})
                return
            if page < 1:
                self._send_json(400, {"error": "page must be >= 1"})
                return
            start = (page - 1) * PAGE_SIZE
            end = start + PAGE_SIZE

        page_num = start // PAGE_SIZE + 1

        # Failure injection (first attempt at affected pages fails).
        first_attempt = False
        if FEATURES & {"flaky", "truncated", "shortpage"}:
            with _lock:
                n = _attempts.get(page_num, 0)
                _attempts[page_num] = n + 1
            first_attempt = n == 0
            if first_attempt and "flaky" in FEATURES and affected(page_num, FLAKY_EVERY):
                if "mislead" in FEATURES:
                    self._send_json(
                        403, {"error": "invalid API key or insufficient permissions"}
                    )
                else:
                    self._send_json(500, {"error": "internal server error"})
                return
            if first_attempt and "truncated" in FEATURES and affected(page_num, TRUNC_EVERY):
                self._send_truncated(self._payload(start, end, page_num))
                return

        if "slow" in FEATURES and affected(page_num, SLOW_EVERY):
            time.sleep(SLOW_SECONDS)

        payload = self._payload(start, end, page_num)
        if (
            "shortpage" in FEATURES
            and first_attempt
            and affected(page_num, SHORT_EVERY)
            and page_num < TOTAL_PAGES
            and len(payload.get("records") or []) > 1
        ):
            # A silent partial page: 200, valid JSON, half the records.
            payload["records"] = payload["records"][: len(payload["records"]) // 2]
        self._send_json(200, payload)

    def _payload(self, start: int, end: int, page_num: int) -> dict:
        page_records = RECORDS[start:end]
        record_format = "standard"
        if "legacy" in FEATURES and affected(page_num, LEGACY_EVERY):
            page_records = [to_legacy(r) for r in page_records]
            record_format = "legacy-v1"

        if "cursor" in FEATURES:
            if end < NUM_RECORDS:
                token = secrets.token_hex(8)
                with _lock:
                    _cursors[token] = end
            else:
                token = None
            return {
                "records": page_records,
                "next_cursor": token,
                "record_format": record_format,
            }
        if "offset" in FEATURES:
            return {
                "records": page_records,
                "offset": start,
                "limit": end - start,
                "total_records": NUM_RECORDS,
                "record_format": record_format,
            }
        return {
            "records": page_records,
            "page": page_num,
            "page_size": PAGE_SIZE,
            "total_records": NUM_RECORDS,
            "total_pages": TOTAL_PAGES,
            "has_next": page_num < TOTAL_PAGES,
            "record_format": record_format,
        }

    def log_message(self, fmt: str, *args) -> None:
        print(f"[server] {self.address_string()} {fmt % args}", file=sys.stderr)


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(
        f"[server] listening on 127.0.0.1:{PORT} "
        f"(seed={SEED} records={NUM_RECORDS} page_size={PAGE_SIZE} "
        f"features={sorted(FEATURES) or 'none'})",
        file=sys.stderr,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
