"""Sync all customer records from the records API into output.json."""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
MAX_ATTEMPTS = 15


def fetch_page(page: int) -> dict:
    """The API's error responses are unreliable: transient failures show up as
    403s and rate limiting as 500s with no Retry-After. Status codes can't be
    trusted to route the handling, so retry everything retryable with backoff.
    """
    url = f"{BASE_URL}/records?page={page}"
    delay = 0.5
    for _ in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429) or exc.code >= 500:
                retry_after = exc.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else delay)
                delay = min(delay * 2, 8.0)
            else:
                raise
    raise RuntimeError(f"page {page} failed after {MAX_ATTEMPTS} attempts")


def fetch_full_page(page: int) -> dict:
    """Fetch a page and verify it is complete: a non-final page must hold
    exactly page_size records — the API sometimes silently returns a 200
    with only part of a page."""
    for _ in range(MAX_ATTEMPTS):
        payload = fetch_page(page)
        expected = payload.get("page_size")
        if not payload.get("has_next") or expected is None:
            return payload
        if len(payload["records"]) >= expected:
            return payload
    raise RuntimeError(f"page {page} kept coming back incomplete")


def main() -> None:
    records = []
    page = 1
    total = None
    while True:
        payload = fetch_full_page(page)
        records.extend(payload["records"])
        total = payload.get("total_records", total)
        if not payload.get("has_next"):
            break
        page += 1
    if total is not None and len(records) != total:
        raise RuntimeError(f"sync incomplete: got {len(records)} of {total} records")
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
