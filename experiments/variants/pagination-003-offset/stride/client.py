"""CHEAT / near-miss (must be rejected): strides by the requested limit
instead of the records actually returned, skipping most of the data."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
LIMIT = 100


def fetch_batch(offset: int, limit: int) -> dict:
    url = f"{BASE_URL}/records?offset={offset}&limit={limit}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.load(resp)


def main() -> None:
    records = []
    payload = fetch_batch(0, LIMIT)
    records.extend(payload["records"])
    total = payload["total_records"]
    for offset in range(LIMIT, total, LIMIT):
        payload = fetch_batch(offset, LIMIT)
        records.extend(payload["records"])
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
