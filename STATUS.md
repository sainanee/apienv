# STATUS — Phase 1 (18–19 Nov 2026) — COMPLETE

## What works

- **Harbor tutorial done.** The official ssh-key-pair task runs end to end:
  `tutorial/jobs/tutorial-oracle-2` finished with reward 1.0. (First attempt
  failed on a transient registry timeout pulling a base image — pre-pulling
  images fixed it.)
- **Task 1 built and running:** `tasks/pagination-001`. A small REST API
  server (stdlib only) serves customer records page by page; `client.py` has
  the bug — it only fetches page 1. The agent must fix it so one run writes
  every record to `/app/output.json`.
- **Resets cleanly.** All task state is generated from a seed
  (`environment/app/datagen.py`); every episode is a fresh container, and the
  grader draws fresh random seeds each grading run (logged, and replayable
  via `APIENV_GRADER_SEEDS`).
- **Grader verified at two levels**, checking retrieved records against
  ground truth across 6 hidden configs (partial last page, exact multiple of
  page size, single page, empty database, …). Exact final state, no LLM
  judging:
  - `experiments/local_check.py` (fast, no Docker): reference → 1; broken
    client, hardcoded output, off-by-one (drops last page) → 0. PASSED.
  - `experiments/verify_grader.sh` (full Harbor + Docker pipeline, 4 oracle
    runs): same results. PASSED. Logs in `experiments/jobs/`.
- **Anti-cheat design:** grading runs in a separate verifier container built
  fresh from the image; only `/app/client.py` is carried over (task.toml
  `artifacts`), so edits to the server or generator don't reach grading, and
  hardcoding fails because graded deployments hold different data.

## Recorded agent runs (claude-haiku-4-5 via claude-code, 25-turn cap)

Key supplied via `apienv/.env` (git-ignored), `--env-file .env`.
Traces (trajectory JSON, agent log, verifier log, fixed client, reward) in
`runs/claude-haiku-attempt-1/` and `-2/`; browse with
`.venv/bin/harbor view ./runs`.

| Attempt | Reward | Steps | Cost | Runtime |
|---|---|---|---|---|
| 1 | 1.0 | 12 | $0.069 | 2m 38s |
| 2 | 1.0 | 11 | $0.043 | 2m 54s |

What attempt 1 did (attempt 2 nearly identical): listed `/app`, read
`client.py` + `server.py`, named the bug ("only fetches page 1, never
loops"), made one Edit adding a `while True` loop over `has_next`
(functionally the reference solution), then started the dev server, ran the
client, counted 23 records in `output.json`, killed the server, re-read the
file, and reported. No flailing, no cheating attempts.

**Implication for Phase 3:** haiku goes 2/2 — this task is far too easy to
produce RL signal on frontier models (the plan wants 20–70% success).
Fine for Phase 1; Phase 2 variants need to be meaningfully harder (or be
evaluated with smaller open models, which is what the training run uses
anyway).

## Pinned versions

| Thing | Version |
|---|---|
| python (uv-managed, in `.venv`) | 3.12.14 |
| uv | 0.12.13 (Homebrew) |
| harbor | 0.26.0 |
| Docker Desktop engine | 29.9.2 |
| task base image | `python:3.12-slim` (no Python deps — stdlib only) |
| tutorial images | `ubuntu:24.04`, `ghcr.io/astral-sh/uv:0.9.7`, pytest 8.4.1 |

Harbor task schema: `schema_version = "1.4"`. Reward contract: verifier
writes `/logs/verifier/reward.txt` (1 or 0).

## What's next (Phase 2, days 4–10)

- 10–15 task variants: auth failures, retry/backoff, timeouts, malformed
  responses, rate limits, pagination variants (cursor-based, offset/limit,
  Link headers). Group near-duplicates so they can be held out together.
- Grader hardening — known gaps to attack, found while building:
  - A malicious client could read `/tests/` at verify time (same container,
    same user). Random seeds already make the static files useless, but the
    seed sits in the server process's env (`/proc/<pid>/environ` is readable
    as the same user) and `datagen.py` is importable. Fix candidates: run the
    client as a different user, or serve ground truth from outside the
    container.
  - The grader trusts `total_pages`/`has_next` from the pristine server —
    fine for now since the verifier server is always pristine.
- Freeze a held-out evaluation set before any tuning.
- Start practitioner outreach (5 conversations by month end).
