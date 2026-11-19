# Bug: record sync misses most of the records

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records. Start it for
  local testing with `python3 server.py` (listens on `127.0.0.1:8000`).
  `GET /records?offset=N&limit=M` returns a slice of records plus metadata.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: on every deployment they checked, `output.json` holds
only a small fraction of the records. The client code "looks right" to the
author, who suspects the server. The API team insists the server is fine and
points at the response metadata.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record the API holds and writes all of them to `/app/output.json`.

## Things to know

- The server's configuration (how many records, how many it serves per
  request) **differs between deployments**. Your fixed client must work for
  any configuration, including everything-in-one-slice and an empty database.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Hardcoding
  records or generating data locally will not pass: only `client.py` is
  collected for grading, and the graded deployments hold different data.
- Local dev config: seed 42, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
