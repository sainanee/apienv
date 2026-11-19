# Bug: some synced records have the wrong field names

The service in `/app` has two parts:

- `server.py` — a small HTTP API that serves customer records, paginated.
  Start it for local testing with `python3 server.py` (listens on
  `127.0.0.1:8000`). The records live on sharded storage; some shards still
  run the **legacy v1 format** and have not been migrated.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of records in
  the **standard format**: `id` (integer), `name`, `email`, `plan`,
  `balance_cents` (integer).

Bug report from downstream: the sync completes and the record count is right,
but some records break the importer — they have fields like `customerId`
and `balanceCents` (as strings) instead of the standard fields. Which
records are affected changes between deployments.

## Your job

Fix `client.py` so that a single run of `python3 client.py` retrieves every
record and writes **all of them in the standard format** to
`/app/output.json`, whatever shard they came from.

## Things to know

- Which pages come from legacy shards **differs between deployments**, as do
  page size and record count. The response metadata says which format a page
  used.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact records
  (standard format, exact types) against what that server actually held.
  Only `client.py` is collected for grading.
- Local dev config: seed 42, page size 5, 23 records. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
