# Bug: record sync dies in three different ways, and nobody can say why

The service in `/app` has two parts:

- `server.pyc` — the records API, a **compiled vendor build**. There is no
  source code; you can run it (`python3 server.pyc`, listens on
  `127.0.0.1:8000`) and observe its behavior, but you cannot read it.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the sync job almost never finishes, and the error is
different every time. Sometimes `HTTP Error 500`, sometimes
`HTTP Error 429: Too Many Requests`, sometimes a Python traceback about
invalid JSON — and sometimes no error at all: the job just sits there for a
long while and then gives up on a page that works fine when fetched by hand.
Rerunning often gets one page further, then dies again. Worst of all, even
the runs that "succeed" are wrong: the downstream import keeps flagging
missing records, so something is quietly dropping data without any error.
The vendor's support says all of it is "expected behavior under load" and
that well-written clients handle it.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, no matter which of the failure modes show up.

## Things to know

- Which requests fail, how often, and the page size and record count all
  **differ between deployments**. Skipped pages mean missing records — the
  sync must be complete and exact. Don't assume a 200 response gave you
  everything it should have: verify completeness.
- Beware: a retry consumes rate-limit allowance too.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading. Graded runs have a time budget of a few minutes.
- Local dev config: 23 records, page size 5. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
