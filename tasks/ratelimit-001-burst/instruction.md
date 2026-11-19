# Bug: record sync crashes with 429 Too Many Requests

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: small deployments sync fine, but on anything larger the
job crashes with `HTTP Error 429: Too Many Requests` after the first few
pages. The API team confirms the gateway rate-limits bursts and says the 429
responses tell well-behaved clients everything they need.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds and writes all of them to `/app/output.json`, staying
within what the rate limiter allows.

## Things to know

- The rate limiter's allowance, the page size and the record count all
  **differ between deployments**. Your fixed client must finish on any of
  them — skipping pages that got a 429 means missing records.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading. Graded runs have a time budget of a few minutes,
  so back off as much as the server asks, but not wildly more.
- Local dev config: seed 42, page size 5, 23 records, burst allowance 5.
  Your client may read `APIENV_BASE_URL` (defaults to
  `http://127.0.0.1:8000`) — the grader uses that variable to point your
  client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
