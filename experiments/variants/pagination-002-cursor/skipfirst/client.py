"""CHEAT / near-miss (must be rejected): follows cursors but only extends
inside the loop, so the first batch is dropped."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")


def fetch_batch(cursor: str | None = None) -> dict:
    url = f"{BASE_URL}/records"
    if cursor:
        url += f"?cursor={cursor}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.load(resp)


def main() -> None:
    records = []
    payload = fetch_batch()
    while payload.get("next_cursor"):
        payload = fetch_batch(payload["next_cursor"])
        records.extend(payload["records"])
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
