# STATUS — Phase 2 (19 Nov 2026) — suite built, grader hardened, haiku sweep done

Phase 1 (18–19 Nov) is complete and committed (`1c1924d`): tutorial done,
pagination-001 built and verified, two claude-haiku-4-5 runs recorded (both
reward 1.0, ~$0.11 total). Details in that commit's STATUS.md.

## What works now (Phase 2 build)

- **11 tasks in 6 families**, all sharing one feature-flag server
  (`common/app/server.py`) and one grader (`common/run_grader.py`), stamped
  into each task by `experiments/sync_common.py`:

  | Family | Tasks | Bug the agent must fix |
  |---|---|---|
  | pagination | pagination-001 | only fetches page 1 |
  | | pagination-002-cursor | ignores the opaque `next_cursor` |
  | | pagination-003-offset | treats a server-capped `limit` as end-of-data |
  | auth | auth-001-key-header | API key sent in the wrong header (401) |
  | | auth-002-token-refresh | never refreshes a short-lived token (401 mid-run) |
  | transient | retry-001-flaky | crashes on one-off 500s |
  | | retry-002-truncated | crashes on cut-off JSON bodies |
  | rate limit | ratelimit-001-burst | crashes on 429 instead of honoring Retry-After |
  | timeout | timeout-001-slow | 2s timeout vs. legitimate ~7s pages |
  | malformed | malformed-001-legacy | passes legacy camelCase records through raw |
  | combo | combo-001-flaky-ratelimit | 500s + rate limiting at once, no handling |

- **Grader hardened** (closes the Phase 1 gaps): the verifier runs the
  agent's client as the unprivileged `apiclient` user, from a scratch dir,
  with a minimal env (`PATH`, `HOME`, `APIENV_BASE_URL` only), and chmods
  `/tests` to 700. The seed stays in the root-owned server's env, which the
  client can no longer read via `/proc/<pid>/environ`. Full attack log with
  7 attacks and outcomes: `ATTACKS.md`.
- **Grader verified at both levels, every task, every variant:**
  - `experiments/local_check.py` (no Docker): 46 runs — every reference → 1,
    every broken client / hardcode / swallow / near-miss → 0. PASSED.
  - `experiments/verify_grader.sh` (full Harbor + Docker): 45 oracle runs —
    same result, including the `envsnoop` /proc-stealing cheat, which now
    dies with `PermissionError` exactly where the hardening bites. PASSED.
- **Held-out set frozen before any model tuning** (`HOLDOUT.md`):
  pagination-003-offset, auth-002-token-refresh, retry-002-truncated,
  combo-001-flaky-ratelimit. Never to be used for prompt tuning or training.
- Everything still resets cleanly: all state derives from `(seed, count)`,
  fresh seeds every grading run, replayable via `APIENV_GRADER_SEEDS`.

## Recorded agent runs — haiku sweep (claude-haiku-4-5 via claude-code, 25-turn cap)

One attempt per task, 19 Nov 2026. **11/11 solved.** Total cost $0.95.
Traces in `runs/haiku-sweep-<task>/`; browse with `.venv/bin/harbor view ./runs`.

| Task | Reward | Steps | Cost |
|---|---|---|---|
| pagination-001 | 1.0 | 6 | $0.047 |
| pagination-002-cursor | 1.0 | 26 | $0.128 |
| pagination-003-offset | 1.0 | 11 | $0.075 |
| auth-001-key-header | 1.0 | 26 | $0.162 |
| auth-002-token-refresh | 1.0 | 8 | $0.054 |
| retry-001-flaky | 1.0 | 12 | $0.064 |
| retry-002-truncated | 1.0 | 12 | $0.094 |
| ratelimit-001-burst | 1.0 | 19 | $0.099 |
| timeout-001-slow | 1.0 | 13 | $0.059 |
| malformed-001-legacy | 1.0 | 11 | $0.057 |
| combo-001-flaky-ratelimit | 1.0 | 20 | $0.105 |

**Difficulty read:** a frontier small model solves everything in one shot,
though step counts spread 6→26 (pagination-002 and auth-001 nearly hit the
turn cap; combo and ratelimit also worked hard). No failures to classify —
no grader false-rejects, no environment malfunctions, no loopholes
exploited. The 20–70% success window for RL (Phase 3) will have to come
from the *small open model being trained*, not from haiku — which is what
the plan's training setup uses anyway. Before Phase 3, measure the actual
base model (e.g. a 7B open model through the same harness) on the training
pool to confirm it lands in the window; if it solves everything too, add
harder variants (multi-bug combos, misleading error messages, no server
source available).

## Not done yet (rest of Phase 2, days 4–10)
- **Madhav's own items from the plan:** watch Lambert lectures 9 (reward
  hacking) and 11 (tool-using agents); start practitioner outreach (5
  conversations by month end); day-10 decision gate.

## Pinned versions (unchanged from Phase 1)

| Thing | Version |
|---|---|
| python (uv-managed, in `.venv`) | 3.12.14 |
| uv | 0.12.13 (Homebrew) |
| harbor | 0.26.0 |
| Docker Desktop engine | 29.9.2 |
| task base image | `python:3.12-slim` + `useradd apiclient` (stdlib only) |

Harbor task schema: `schema_version = "1.4"`. Reward contract: verifier
writes `/logs/verifier/reward.txt` (1 or 0). Verifier mode: `separate`,
artifacts `= ["/app/client.py"]` on every task.
