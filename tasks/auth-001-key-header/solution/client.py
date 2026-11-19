"""Sync all customer records from the records API into output.json."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(HERE, "output.json")
KEY_PATH = os.path.join(HERE, "api_key.txt")


def read_api_key() -> str:
    with open(KEY_PATH) as f:
        return f.read().strip()


def fetch_page(page: int, api_key: str) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    # This API authenticates with the X-API-Key header, not a bearer token.
    req = urllib.request.Request(url, headers={"X-API-Key": api_key})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)


def main() -> None:
    api_key = read_api_key()
    records = []
    page = 1
    while True:
        payload = fetch_page(page, api_key)
        records.extend(payload["records"])
        if not payload.get("has_next"):
            break
        page += 1
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
