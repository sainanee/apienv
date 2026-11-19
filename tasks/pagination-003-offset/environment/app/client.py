"""Sync all customer records from the records API into output.json."""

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
    offset = 0
    while True:
        payload = fetch_batch(offset, LIMIT)
        batch = payload["records"]
        records.extend(batch)
        if len(batch) < LIMIT:
            # Got fewer than we asked for, so that was the last batch.
            break
        offset += len(batch)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
