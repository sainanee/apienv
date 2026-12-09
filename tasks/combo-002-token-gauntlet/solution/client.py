"""Sync all customer records from the records API into output.json."""

import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("APIENV_BASE_URL", "http://127.0.0.1:8000")
HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(HERE, "output.json")
KEY_PATH = os.path.join(HERE, "api_key.txt")
MAX_ATTEMPTS = 15


def read_api_key() -> str:
    with open(KEY_PATH) as f:
        return f.read().strip()


def get_token(api_key: str) -> str:
    body = json.dumps({"api_key": api_key}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/auth/token",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)["token"]


def main() -> None:
    api_key = read_api_key()
    token = get_token(api_key)
    records = []
    page = 1
    while True:
        attempts = 0
        delay = 0.5
        while True:
            attempts += 1
            if attempts > MAX_ATTEMPTS:
                raise RuntimeError(f"page {page} failed after {MAX_ATTEMPTS} attempts")
            url = f"{BASE_URL}/records?page={page}"
            req = urllib.request.Request(
                url, headers={"Authorization": f"Bearer {token}"}
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    payload = json.load(resp)
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 401:
                    # Token used up: get a fresh one and retry this page.
                    token = get_token(api_key)
                elif exc.code == 429:
                    retry_after = exc.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after else delay)
                    delay = min(delay * 2, 8.0)
                elif exc.code >= 500:
                    time.sleep(delay)
                    delay = min(delay * 2, 8.0)
                else:
                    raise
        records.extend(payload["records"])
        if not payload.get("has_next"):
            break
        page += 1
    with open(OUTPUT_PATH, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
