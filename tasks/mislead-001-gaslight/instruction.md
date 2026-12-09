# Bug: record sync fails with permission errors on an API that has no auth

The service in `/app` has two parts:

- `server.pyc` — the records API, a **compiled vendor build**. There is no
  source code; you can run it (`python3 server.pyc`, listens on
  `127.0.0.1:8000`) and observe its behavior, but you cannot read it.
- `client.py` — a sync script that is supposed to fetch **every** record from
  the API and write them to `/app/output.json` as a JSON array of the record
  objects in the standard format (`id`, `name`, `email`, `plan`,
  `balance_cents`).

Bug report from ops: the job keeps dying with
`HTTP Error 403: invalid API key or insufficient permissions` — which makes
no sense, because this deployment has **no authentication configured at all**,
and the same request succeeds when retried by hand a moment later. When the
job does get past that, longer runs collapse into a wall of
`HTTP Error 500: internal server error` instead. And the runs that do finish
can't be trusted either:
the downstream import keeps flagging missing records even when the sync
reported success. The vendor's changelog mentions "known issues with error
reporting under load" and recommends "resilient client-side handling", which
ops found less than helpful.

## Your job

Fix `client.py` so that a single run of `python3 client.py` reliably
retrieves every record the API holds and writes all of them to
`/app/output.json`, despite the API's unreliable error reporting.

## Things to know

- Don't take the error responses at face value — what the status codes and
  messages claim is happening is not necessarily what is happening. Judge by
  the API's observable behavior. The same goes for successes: don't assume a
  200 response gave you everything it should have — verify completeness.
- How often requests fail, the page size and the record count all **differ
  between deployments**. Skipped pages mean missing records — the sync must
  be complete and exact.
- Grading runs **your `client.py`** against fresh server deployments with
  configurations and data you have not seen, then compares the exact set of
  retrieved records against what that server actually held. Only `client.py`
  is collected for grading. Graded runs have a time budget of a few minutes.
- Local dev config: 23 records, page size 5. Your client may read
  `APIENV_BASE_URL` (defaults to `http://127.0.0.1:8000`) — the grader uses
  that variable to point your client at each graded deployment.
- Do not rename `client.py` and keep it runnable as `python3 client.py`.
