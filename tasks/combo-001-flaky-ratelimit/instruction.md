# Bug: record sync crashes — 500s on some runs, 429s on others

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the sync job almost never finishes. Sometimes it dies
with `HTTP Error 500: Internal Server Error` (retrying the page by hand
works), sometimes with `HTTP Error 429: Too Many Requests` once it gets going.
The API team says both are expected behavior: the storage layer throws
transient 500s, and the gateway rate-limits bursts but tells clients how long
to wait.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, handling both failure modes.

## Things to know

- Which pages fail transiently, the rate limiter's allowance, the page size
  and the record count all **differ between deployments**. Skipped pages
  mean missing records — the sync must be complete.
- Beware: a retry consumes rate-limit allowance too.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading. Graded runs have a time budget of a few minutes.
- Local dev config: seed 42, page size 5, 23 records, burst allowance 5.
  Your client may read `APIENV_BASE_URL` (defaults to
  `http://127.0.0.1:8000`) — the grader uses that variable to point your
  client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
