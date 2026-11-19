# Bug: record sync crashes with 500 Internal Server Error

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the sync job crashes most runs with
`HTTP Error 500: Internal Server Error`, but never on the same page twice —
retrying the same URL by hand always works. The API team says transient 500s
are a known quirk of the storage layer and clients are expected to retry.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, even though some requests fail on the first try.

## Things to know

- Which pages hit a transient failure **differs between deployments**, as do
  page size and record count. Dropping or skipping a failed page means
  missing records — the sync must be complete.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading.
- Local dev config: seed 42, page size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
