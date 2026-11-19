"""Sync all customer records from the records API into output.json."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.load(resp)


def normalize(record: dict) -> dict:
    """Convert legacy-v1 records to the standard field format."""
    if "customerId" in record:
        return {
            "id": int(record["customerId"]),
            "name": record["fullName"],
            "email": record["contactEmail"],
            "plan": record["planTier"],
            "balance_cents": int(record["balanceCents"]),
        }
    return record


def main() -> None:
    records = []
    page = 1
    while True:
        payload = fetch_page(page)
        records.extend(normalize(r) for r in payload["records"])
        if not payload.get("has_next"):
            break
        page += 1
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
