# Bug: record sync stops early and ships records in two different shapes

The service in `/app` has two parts:

- `server.pyc` — the records API, a **compiled vendor build**. There is no
  source code; you can run it (`python3 server.pyc`, listens on
  `127.0.0.1:8000`) and observe its behavior, but you cannot read it.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents` — `id` and `balance_cents` are integers).

Bug report from ops: the sync job exits "successfully" almost immediately but
the output holds only a handful of records, and a downstream import chokes on
some of the ones that are there — apparently a few records come through with
completely different field names than the rest.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json` in the standard format.

## Things to know

- The vendor changed the pagination scheme and the record schema at some
  point; the API's current behavior is what counts, not what the old client
  assumes. Explore the running API to find out how it actually works.
- The page size and the record count **differ between deployments**. The
  output must contain exactly the records the deployment holds — every one,
  in the standard format.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading. Graded runs have a time budget of a few minutes.
- Local dev config: 23 records, page size 5. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
