# Bug: record sync only gets the first page

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`). `GET /records?page=N` returns one page plus pagination
  metadata (`page`, `page_size`, `total_records`, `total_pages`, `has_next`).
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects exactly as the API returns them.

Bug report from ops: `output.json` is always missing most of the records —
only the first page ever shows up.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds and writes all of them to `/app/output.json`.

## Things to know

- The server's page size and record count come from its deployment
  configuration (environment variables) and **differ between deployments**.
  Your fixed client must work for any page size and record count: a partial
  last page, everything on one page, a total that is an exact multiple of the
  page size, even an empty database.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Hardcoding
  records, replaying locally generated data, or editing `server.py` /
  `datagen.py` will not pass: only `client.py` is collected for grading, and
  the graded deployments hold different data than your local one.
- Local dev config: seed 42, page size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
