# Bug: record sync crashes with timeouts

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: ever since the analytics backfill started, the sync job
dies with `TimeoutError` or `The read operation timed out` partway through.
The API team says some pages legitimately take up to ~10 seconds right now,
that this is expected to continue, and that the data that eventually comes
back is correct.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds and writes all of them to `/app/output.json`, even
though some pages respond slowly.

## Things to know

- Which pages are slow **differs between deployments**, as do page size and
  record count. Skipping a slow page means missing records — the sync must
  be complete.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading.
- Local dev config: seed 42, page size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
