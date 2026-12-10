# STATUS — Phase 3 started (9 Dec 2026) — baseline scaffold built and smoke-tested

## Phase 3 baseline scaffold (9 Dec)

- **Scaffold = Harbor's built-in `terminus-2` bash agent**, not a hand-rolled
  one: it is the same external-agent pattern `trl.experimental.harbor` drives
  during GRPO rollouts (OpenAI-compatible endpoint via LiteLLM, `api_base`,
  `max_turns`, `temperature`, even `collect_rollout_details` for logprobs).
  Baseline and training therefore share one scaffold, as the plan requires.
- `experiments/baseline/sweep.sh` — 8 attempts × 7 training-pool tasks
  (holdout excluded) in one Harbor job; model/endpoint swappable via
  `MODEL=` / `API_BASE=` env vars. `experiments/baseline/summarize.py`
  prints per-task success vs the 20–70% RL window. See
  `experiments/baseline/README.md`.
- **Task image now includes tmux** (`sync_common.py` Dockerfile template):
  terminus-2 runs the shell through tmux and its runtime self-install fails
  on the slim image (apt lists deleted, no compiler). Baked in instead —
  also saves 1–2 min/episode during RL. All 11 tasks restamped;
  `local_check.py` re-passed (46/46).
- **Smoke test passed** (`runs/terminus-smoke`): terminus-2 +
  claude-haiku-4-5 on pagination-001 → reward 1.0, 0 exceptions, $0.04.
- **Baseline run (9 Dec, `runs/qwen35-9b-baseline-v2`)**: Qwen3.5-9B
  (Apache-2.0 open weights, the GRPO training candidate; the plan's
  qwen3-8b no longer exists on OpenRouter) via OpenRouter, 8 attempts × 7
  training tasks = 56 episodes, temp 0.7, 25-turn cap, max_tokens 8192.
  **55/56 solved (98%), zero exceptions, $0.52.** Every task >70% →
  0/7 in the 20–70% RL window:

  | task | rate | | task | rate |
  |---|---|---|---|---|
  | auth-001-key-header | 100% | | ratelimit-001-burst | 100% |
  | malformed-001-legacy | 100% | | retry-001-flaky | 100% |
  | pagination-001 | 88% | | timeout-001-slow | 100% |
  | pagination-002-cursor | 100% | | | |

  Lessons: (1) `-p` takes ONE path — use `-p tasks` + `-i` globs for
  multi-task jobs (first attempt silently ran only the last task);
  (2) free-tier OpenRouter 402s on terminus's default 131k max_tokens —
  capped via `llm_call_kwargs`; credits now funded ($10).
- **Verdict: the original pool is too easy for the training model** — so it
  was hardened the same day (below).

## Hardened tasks (9 Dec) — calibrated into the RL window

Four new tasks built on three levers, each verified (local_check + Harbor
oracle) and swept 8× on Qwen3.5-9B per iteration (~$0.30/iteration):

1. **Blind tasks** — image ships only compiled bytecode (`server.pyc`, -OO,
   features baked into the module, no APIENV env leak); the agent must debug
   the API empirically. Machinery: `BLIND = True` in task_spec.py →
   sync_common bakes DEFAULT_FEATURES and adds a compileall+rm layer.
2. **`mislead` server feature** — flaky 500s present as 403 auth errors;
   rate limiting presents as 500 with no Retry-After.
3. **`shortpage` server feature** — first attempt at some non-final pages
   returns a valid-JSON 200 with half the records. Silent data loss: the
   only failure mode blanket retrying cannot fix; clients must *verify*
   completeness (page_size/total_records) and refetch.

  | Task | Mechanisms | Qwen3.5-9B | Verdict |
  |---|---|---|---|
  | combo-002-token-gauntlet | token TTL × ratelimit × flaky, source visible | 50% | **train** |
  | blind-002-storm | flaky+ratelimit+truncated+slow+shortpage, blind | 25% | **train** |
  | blind-001-cursor-legacy | cursor+legacy schema, blind | 75% | train (edge) |
  | mislead-001-gaslight | mislead+shortpage, blind | 0% | **headroom eval** |
  | pagination-001 (orig.) | plain pagination | 88% | edge |

  Iteration history on storm/gaslight: visible failure modes alone → 88%
  (blanket retry beats anything loud); `slow` 12s pages → no change (agents
  omit urlopen timeouts); `shortpage` → storm 25%, gaslight 0% across three
  easing attempts (every agent fails by silent count mismatch at scale —
  completeness validation is absent from the base model's repertoire).

- **Training pool for GRPO**: combo-002 (50%), blind-002-storm (25%),
  blind-001 (75%). gaslight stays out as a frozen headroom eval: it shares
  the shortpage mechanism with storm, so post-training transfer
  storm→gaslight is the generalization result worth reporting.
- **Grader integrity maintained**: every iteration re-passed local_check
  (references 1, broken/cheats 0) and Harbor oracle before sweeping.
- OpenRouter spend so far: $3.58 of $10.

# Phase 2 (19 Nov 2026) — suite built, grader hardened, haiku sweep done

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

## GPU training run — prepped, waiting on Azure quota (9 Dec 2026)

- Compute: Arbor's Azure startup credits — $9,580.45 of $10k left, expire
  28 Apr 2028, billing profile under madhav@usearbor.ai. The run is $0 cash.
- Quota: NC A100 v4 (1x A100 80GB, East US 2) filed as support request
  2612090030004514 (self-serve adjust was refused; ticket pending).
- Scaffold in `experiments/training/`: bootstrap.sh (driver/Docker/TRL main +
  OpenEnv v0.15.0 pinned), make_pool.sh (copies the 3 training tasks; OpenEnv
  skips symlinks), serve_vllm.sh + serve_harbor.sh + train.sh (TRL's
  async_grpo_harbor example: HarnessAsyncGRPOTrainer, docker sandbox, local
  tasks dir, LoRA r=32 on Qwen3.5-9B, single-GPU memory split), README.md
  (az commands, sanity ladder, before/after eval plan, risks).
- API facts verified against TRL main docs + OpenEnv v0.15.0 source: local
  dataset dirs OK, sandbox `docker` OK, MAX_CONCURRENT_ENVS >= rollouts+1,
  OpenEnv checkout tag must match installed wheel (PYTHONPATH trick).
- Caveat logged: training harness is mini-swe-agent (in-sandbox), baseline
  window was measured with terminus-2 — re-measure pool rates during the
  sanity ladder.
- Google for Startups: application rejected 13 Nov (team verification),
  replied same day (case #00320470), no response in 4 weeks — follow-up nudge
  pending Madhav's go-ahead.

## Harness dry run — local, no GPU (10 Dec 2026)

- Ran the OpenEnv rollout path (docker sandbox, capture proxy, verifier
  reward) on the Mac against OpenRouter Qwen3.5-9B: K=8 x 3 pool tasks x 2
  harnesses (experiments/training/dryrun_sweep.sh).
- terminus-2 (= baseline harness, built-in OpenEnv seam): blind-001 8/8,
  storm 4/8, combo-002 6/8 (2 timeouts at 900s). 0 capture failures,
  139-534s/rollout. Chosen as the training harness — harness-mismatch risk
  closed.
- mini-swe-agent rejected: 16/22 errored (900s timeouts, ModelNotFoundError
  flakes), 3-6x slower.
- Actions folded into runbook: --harness terminus-2 in train.sh;
  agent_timeout_sec >=900 and agent_step_limit ~60; blind-001 likely too easy
  now (8/8 -> zero GRPO advantage) — re-check and maybe drop from pool.
- Rates ~25pts above Phase 3 calibration uniformly; check sampling-config
  parity before the GPU run.
