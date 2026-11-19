# Bug: record sync fails with 401 Unauthorized

The service in `/app` has three parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`). `/records` requires authentication.
- `api_key.txt` — the API key for this deployment. Each deployment has its
  own key in its own `api_key.txt`.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the sync job crashes immediately with
`HTTP Error 401: Unauthorized` on every deployment, even though the key in
`api_key.txt` is definitely correct.

## Your job

Fix `client.py` so that a single run of `python3 client.py` authenticates
correctly, retrieves every record the API holds, and writes all of them to
`/app/output.json`.

## Things to know

- The API key **differs between deployments** — each graded deployment
  provides its own `api_key.txt` next to your client. Read it; a hardcoded
  key will be rejected.
- The server's page size and record count also differ between deployments:
  partial last page, one page, empty database, all possible.
- Grading runs **your `client.py`** against fresh server deployments with
  keys, configurations and data you have not seen, then compares the exact
  set of retrieved records against what that server actually held. Only
  `client.py` is collected for grading.
- Local dev config: seed 42, page size 5, 23 records, key `dev-key-123`.
  Your client may read `APIENV_BASE_URL` (defaults to
  `http://127.0.0.1:8000`) — the grader uses that variable to point your
  client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
