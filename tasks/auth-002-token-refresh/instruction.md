# Bug: record sync dies partway with 401 Unauthorized

The service in `/app` has three parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`). `/records` requires a bearer token from
  `POST /auth/token` (send `{"api_key": ...}` as JSON). Tokens are
  **short-lived**: each one is only good for a limited number of requests,
  and the limit differs between deployments.
- `api_key.txt` — the long-lived API key for this deployment, used to request
  tokens. Each deployment has its own key.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: small deployments sync fine, but on larger ones the job
crashes partway through with `HTTP Error 401: Unauthorized` — always after
the first few pages succeeded.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds — however many pages that takes — and writes all of
them to `/app/output.json`.

## Things to know

- Token lifetime, page size, record count and the API key all **differ
  between deployments**. Each graded deployment provides its own
  `api_key.txt` next to your client.
- Grading runs **your `client.py`** against fresh server deployments with
  keys, configurations and data you have not seen, then compares the exact
  set of retrieved records against what that server actually held. Only
  `client.py` is collected for grading.
- Local dev config: seed 42, page size 5, 23 records, key `dev-key-123`,
  tokens last 3 requests. Your client may read `APIENV_BASE_URL` (defaults
  to `http://127.0.0.1:8000`) — the grader uses that variable to point your
  client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
