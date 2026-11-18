"""Records API server (stdlib only).

Config comes from env vars so each deployment can differ:
  APIENV_SEED         seed for record generation   (default 42)
  APIENV_NUM_RECORDS  how many records exist       (default 23)
  APIENV_PAGE_SIZE    records per page             (default 5)
  APIENV_PORT         listen port                  (default 8000)

Endpoints:
  GET /health            -> {"status": "ok"}
  GET /records?page=N    -> one page of records (1-based; default page 1)

The page size is fixed by the deployment; clients cannot change it.
"""

import json
import math
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from datagen import generate_records

SEED = int(os.environ.get("APIENV_SEED", "42"))
NUM_RECORDS = int(os.environ.get("APIENV_NUM_RECORDS", "23"))
PAGE_SIZE = int(os.environ.get("APIENV_PAGE_SIZE", "5"))
PORT = int(os.environ.get("APIENV_PORT", "8000"))

RECORDS = generate_records(SEED, NUM_RECORDS)
TOTAL_PAGES = math.ceil(NUM_RECORDS / PAGE_SIZE)


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(200, {"status": "ok"})
            return
        if parsed.path == "/records":
            query = parse_qs(parsed.query)
            try:
                page = int(query.get("page", ["1"])[0])
            except ValueError:
                self._send_json(400, {"error": "page must be an integer"})
                return
            if page < 1:
                self._send_json(400, {"error": "page must be >= 1"})
                return
            start = (page - 1) * PAGE_SIZE
            page_records = RECORDS[start : start + PAGE_SIZE]
            self._send_json(
                200,
                {
                    "records": page_records,
                    "page": page,
                    "page_size": PAGE_SIZE,
                    "total_records": NUM_RECORDS,
                    "total_pages": TOTAL_PAGES,
                    "has_next": page < TOTAL_PAGES,
                },
            )
            return
        self._send_json(404, {"error": "not found"})

    def log_message(self, fmt: str, *args) -> None:
        print(f"[server] {self.address_string()} {fmt % args}", file=sys.stderr)


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(
        f"[server] listening on 127.0.0.1:{PORT} "
        f"(seed={SEED} records={NUM_RECORDS} page_size={PAGE_SIZE})",
        file=sys.stderr,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
