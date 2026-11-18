# apienv — RL environment: debugging broken API integrations

Harbor-based task suite where an agent gets a terminal and must fix broken
API client code. Graded on exact final state (the records actually
retrieved), never on the code and never by an LLM judge.

## Layout

```
.venv/               uv venv, python 3.12 (harbor pinned — see STATUS.md)
tutorial/            Harbor's official ssh-key-pair tutorial task (done first)
tasks/
  pagination-001/    Task 1: client only fetches the first page of records
    instruction.md     what the agent is told
    environment/       Dockerfile + app/ (server.py, datagen.py, client.py)
    solution/solve.sh  reference fix (oracle agent runs this)
    tests/             grader: run_grader.py + test.sh (verifier entrypoint)
experiments/
  variants/          client variants: reference, broken, hardcode, offbyone
  local_check.py     fast grader check, no Docker (venv python only)
  verify_grader.sh   same check through the full Harbor + Docker pipeline
  jobs/              Harbor job output from grader checks
runs/                recorded agent attempts (traces)
```

## How the task works

- `environment/app/datagen.py` generates every record deterministically from
  `(seed, count)` — one source of truth for server and grader. Episode state
  is fully reset by rebuilding the container; the dev config is seed 42,
  page size 5, 23 records.
- The agent must fix `/app/client.py` so one run writes **every** record to
  `/app/output.json`.
- Grading runs in a **separate verifier container** (fresh image). Only
  `/app/client.py` crosses over (declared as an artifact in `task.toml`), so
  tampering with the server or generator can't affect grading. The grader
  starts 6 hidden server configs (partial last page, exact multiple, single
  page, empty DB, …) with **fresh random seeds each grading run**, runs the
  agent's client against each, and compares retrieved records to ground
  truth exactly. Reward 1 only if all 6 match.

## Commands

```bash
# fast grader check (no Docker): reference passes, 3 cheats fail
.venv/bin/python experiments/local_check.py

# same through Harbor + Docker (4 oracle runs)
experiments/verify_grader.sh

# reference solution through Harbor
.venv/bin/harbor run -p tasks/pagination-001 -a oracle -o ./jobs --job-name oracle

# real agent attempt (needs ANTHROPIC_API_KEY exported)
.venv/bin/harbor run -p tasks/pagination-001 -a claude-code \
  -m anthropic/claude-haiku-4-5 -o ./runs --job-name claude-haiku-attempt

# browse traces
.venv/bin/harbor view ./runs
```
