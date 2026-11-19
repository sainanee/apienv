"""Sync all customer records from the records API into output.json."""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
MAX_ATTEMPTS = 5


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code >= 500:
                last_error = exc
                time.sleep(0.2 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"page {page} kept failing: {last_error}")


def main() -> None:
    records = []
    page = 1
    while True:
        payload = fetch_page(page)
        records.extend(payload["records"])
        if not payload.get("has_next"):
            break
        page += 1
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
