"""Sync all customer records from the records API into output.json."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")

# Some pages legitimately take ~10 seconds while the analytics backfill runs,
# so give each request enough headroom instead of failing fast.
REQUEST_TIMEOUT = 30


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
        return json.load(resp)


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
