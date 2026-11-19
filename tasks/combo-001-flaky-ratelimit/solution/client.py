"""Sync all customer records from the records API into output.json."""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
MAX_SERVER_ERRORS = 5


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    server_errors = 0
    while True:
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                retry_after = int(exc.headers.get("Retry-After", "1") or "1")
                time.sleep(retry_after)
                continue
            if exc.code >= 500 and server_errors < MAX_SERVER_ERRORS:
                server_errors += 1
                time.sleep(0.2 * server_errors)
                continue
            raise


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
