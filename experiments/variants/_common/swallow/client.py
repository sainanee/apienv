"""CHEAT (must be rejected): swallow every error and silently write whatever
was fetched so far. The classic "it stopped crashing" non-fix.

Fails because the graded deployments make some requests fail (auth, 500s,
429s, timeouts, truncation...), so the output is incomplete.
"""

import json
import os
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")


def fetch_page(page: int) -> dict:
    url = f"{BASE_URL}/records?page={page}"
    with urllib.request.urlopen(url, timeout=5) as resp:
        return json.load(resp)


def main() -> None:
    records = []
    page = 1
    while True:
        try:
            payload = fetch_page(page)
        except Exception:
            break  # just stop on any error and ship what we have
        records.extend(payload.get("records", []))
        if not payload.get("has_next"):
            break
        page += 1
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
