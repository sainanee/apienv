# Bug: record sync crashes with a JSON parse error

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the sync job crashes most runs with
`json.decoder.JSONDecodeError: Unterminated string ...` — the response body
appears to arrive cut off mid-record. Fetching the same page again by hand
returns perfectly valid JSON. The network team blames a flaky proxy and says
clients should just fetch again.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, even though some responses arrive truncated on the first
try.

## Things to know

- Which pages arrive truncated **differs between deployments**, as do page
  size and record count. Skipping an unparseable page means missing records —
  the sync must be complete.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading.
- Local dev config: seed 42, page size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
