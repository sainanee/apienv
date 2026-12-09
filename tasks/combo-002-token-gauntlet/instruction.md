# Bug: record sync dies with 401s, 429s, and 500s — all three, in one run

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated,
  behind short-lived bearer tokens. Start it for local testing with
  `python3 server.py` (listens on `127.0.0.1:8000`). The API key for the
  local deployment is in `/app/api_key.txt`.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: on small datasets the job sometimes works, but on real
ones it always dies — usually `HTTP Error 401` partway through, sometimes
`429: Too Many Requests`, occasionally a `500`. The API team says this is all
documented behavior: tokens are only valid for a handful of requests each,
the gateway rate-limits bursts (and tells clients how long to wait), and the
storage layer throws transient 500s.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, handling all three failure modes — including when they
interact.

## Things to know

- The token lifetime, the rate limiter's allowance, which pages throw
  transient 500s, the page size and the record count all **differ between
  deployments**. Skipped pages mean missing records — the sync must be
  complete.
- Beware: every request to the records endpoint — including ones that come
  back 401 or get retried — consumes rate-limit allowance, and a successful
  request consumes one use of the token's budget.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen (each with its own fresh API key
  written next to your client as `api_key.txt`), then compares the exact set
  of retrieved records against what that server actually held. Only
  `client.py` is collected for grading. Graded runs have a time budget of a
  few minutes.
- Local dev config: seed 42, page size 5, 23 records, token TTL 3 requests,
  burst allowance 5. Your client may read `APIENV_BASE_URL` (defaults to
  `http://127.0.0.1:8000`) — the grader uses that variable to point your
  client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
