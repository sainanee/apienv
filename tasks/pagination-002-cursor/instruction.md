# Bug: record sync only gets some of the records

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records. Start it for
  local testing with `python3 server.py` (listens on `127.0.0.1:8000`).
  `GET /records` returns a batch of records; this API paginates with an
  **opaque cursor**, not page numbers.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: `output.json` never has more than a handful of records,
no matter how many customers exist.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds and writes all of them to `/app/output.json`.

## Things to know

- The server's batch size and record count come from its deployment
  configuration and **differ between deployments**. Your fixed client must
  work for any sizes, including a single batch and an empty database.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Hardcoding
  records or generating data locally will not pass: only `client.py` is
  collected for grading, and the graded deployments hold different data.
- Local dev config: seed 42, batch size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
