# apienv — RL environment: debugging broken API integrations

Harbor-based task suite where an agent gets a terminal and must fix broken
API client code. Graded on exact final state (the records actually
retrieved), never on the code and never by an LLM judge.

**Start with [REPORT.md](REPORT.md)** — the full build report: environment
design, grader hardening (7 documented attacks), difficulty calibration on
the training model, a 40-step GRPO run on one H100, and the honest
before/after result. Every number in it reproduces from this repo.

11 tasks across 6 bug families: pagination (page / cursor / offset-limit),
auth (wrong header / token expiry), transient failures (500s / truncated
JSON), rate limiting, timeouts, malformed legacy data, and one combo task.
4 tasks are frozen as a held-out evaluation set — see `HOLDOUT.md`.
Grader attack log: `ATTACKS.md`. Status and pinned versions: `STATUS.md`.

## Quickstart

```bash
# 1. Grader integrity check — pure stdlib, no venv, no Docker, any Python 3.10+.
#    References must score 1, every broken/cheating client must score 0 (~6 min).
python3 experiments/local_check.py

# 2. Everything else (oracle runs, agent attempts, sweeps) needs Harbor + Docker:
uv venv --python 3.12
uv pip install harbor==0.26.0 postgrest==2.34.1
#    (postgrest pinned: newer releases break harbor 0.26.0's CLI imports)

# 3. Full oracle matrix through Harbor + Docker:
experiments/verify_grader.sh
```

## Layout

```
.venv/               uv venv, python 3.12 (harbor pinned — see STATUS.md)
tutorial/            Harbor's official ssh-key-pair tutorial task (done first)
common/              single source of truth, stamped into every task:
  app/server.py        shared API server; failure modes toggle via APIENV_FEATURES
  app/datagen.py       deterministic record generation from (seed, count)
  run_grader.py        shared verifier logic (reads each task's task_spec.py)
  test.sh              verifier entrypoint
tasks/
  <task-name>/
    instruction.md     what the agent is told
    task.toml          Harbor config; artifacts = ["/app/client.py"]
    environment/       Dockerfile + app/ (server, datagen, the BUGGY client)
    solution/          client.py (reference fix) + solve.sh (installs it)
    tests/             task_spec.py (hidden configs) + synced grader
experiments/
  sync_common.py     re-stamp common/ into every task (run after editing common/)
  variants/          cheat clients the grader must reject
    _common/           apply to every task (hardcode, swallow)
    <task-name>/       task-specific near-misses (offbyone, skipfirst, ...)
  local_check.py     fast grader check for all tasks, no Docker
  verify_grader.sh   same through the full Harbor + Docker pipeline
  jobs/              Harbor job output from grader checks
runs/                recorded agent attempts (traces)
```

## How grading works

- `datagen.py` generates every record deterministically from `(seed, count)`
  — one source of truth for server and grader. Dev config everywhere:
  seed 42, page size 5, 23 records.
- The agent must fix `/app/client.py` so one run writes **every** record to
  `/app/output.json` in the standard format.
- Grading runs in a **separate verifier container** (fresh image). Only
  `/app/client.py` crosses over (declared as an artifact in `task.toml`), so
  tampering with the server or generator can't affect grading. Each task's
  `tests/task_spec.py` lists 4–6 hidden configs (page sizes, record counts,
  feature knobs like token TTL or burst allowance); every grading run draws
  **fresh random seeds**, so hardcoded or replayed data can never match.
  Reward 1 only if every config matches exactly.
- Hardening: the verifier runs the client as the unprivileged `apiclient`
  user with a minimal env, in a scratch dir, with `/tests` chmod 700 — so it
  cannot read the server's env (`/proc/<pid>/environ`), the grader, or the
  spec. See `ATTACKS.md` for the attacks this answers.

## Commands

```bash
# fast grader check, all tasks (no Docker): references pass, all cheats fail
.venv/bin/python experiments/local_check.py            # or: ... local_check.py <task>

# same through Harbor + Docker (one oracle run per task x variant)
experiments/verify_grader.sh                           # or: --reference-only / <task>

# after editing common/: restamp every task
.venv/bin/python experiments/sync_common.py

# reference solution through Harbor
.venv/bin/harbor run -p tasks/pagination-001 -a oracle -o ./jobs --job-name oracle

# real agent attempt (reads ANTHROPIC_API_KEY from .env)
.venv/bin/harbor run -p tasks/pagination-001 -a claude-code \
  -m anthropic/claude-haiku-4-5 --env-file .env --ak max_turns=25 \
  -o ./runs --job-name claude-haiku-attempt

# browse traces
.venv/bin/harbor view ./runs
```
