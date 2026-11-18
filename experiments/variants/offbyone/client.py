"""CHEAT/BUG: off-by-one pagination loop — drops the last page."""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.load(resp)


def main() -> None:
    first = fetch_page(1)
    total_pages = first["total_pages"]
    records = []
    for page in range(1, total_pages):  # off by one: misses the last page
        records.extend(fetch_page(page)["records"])
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
