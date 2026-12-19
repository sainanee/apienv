# apienv: an RL environment for API-integration debugging — build report

*Nov 18 – Dec 15, 2026. One person, a laptop, API credits, and one rented H100.*

## TL;DR

I built a Harbor-based RL environment where coding agents debug broken API
integrations (pagination, auth, retries, rate limits, timeouts, malformed
data), hardened the grader against seven concrete cheating strategies, froze
a held-out eval set before any model ever touched the tasks, calibrated task
difficulty onto the actual training model, and ran a complete GRPO training
loop (TRL async GRPO + vLLM + LoRA on Qwen3.5-9B) on a single H100 —
measuring before vs. after on the frozen holdout through the identical
harness.

The honest headline: **the pipeline works end-to-end; 40 steps on a 3-task
pool did not move the needle** (46/64 → 47/64 on the eval set). The eval
design says exactly why, and that diagnosis — not a cherry-picked win — is
the result. Every claim below is reproducible from this repo.

## How to read this report

Each section opens with a short **primer** — what the section is about, in
plain language, and why it matters — followed by the full detail. If you
read only the primers, you get the whole story in about two minutes. The
sections build on each other in order:

1. **The environment** — what the tasks are and how an agent experiences one.
2. **Grading** — how reward is computed, and the attack log that shows it
   can't be gamed.
3. **Calibration** — how I measured task difficulty on the model actually
   being trained, and why frontier models are the wrong yardstick.
4. **The training run** — the GRPO setup, the single-GPU recipe, and what
   the run looked like.
5. **Results** — before vs. after on the frozen holdout, and what the
   numbers do and don't support.
6. **Cost ledger** — what everything cost, mistakes included.
7. **Run it cold** — the commands another engineer needs to reproduce this.
8. **What this demonstrates** — the claim this whole package supports.

---

## 1. The environment

> **Primer.** An RL environment for coding agents is a repeatable exercise:
> drop the agent into a sandbox containing a broken program, let it
> investigate and edit, then check whether its fix actually works. Here the
> broken program is always an API *client* — code that talks to a web
> service — and the bugs are the ones that dominate real integration work:
> missing pages of data, expired auth tokens, flaky servers, rate limits.
> The design goal is a **task factory**, not a task list: one configurable
> server mints many tasks, and difficulty is a set of dials rather than a
> rewrite. **Takeaway:** eleven tasks across six bug families, all generated
> from one server, with three difficulty levers that were added when the
> originals proved too easy.

### What the agent sees

The agent gets a Docker sandbox with a broken `/app/client.py` talking to a
local API server, plus a task description like a real bug ticket ("the
export is missing records"). It can read code, run the client, probe the
API, and edit — whatever a human debugger would do. It never sees the
grading data.

### The task factory

All eleven base tasks come from one feature-flag API server
(`common/app/server.py`) and are graded by one verifier
(`common/run_grader.py`); `experiments/sync_common.py` stamps both into
Harbor task directories. A new task is a new flag combination plus a broken
client — minutes of work, not days. That's the property that matters
commercially: tasks are cheap to mint, so difficulty (Section 3) becomes
the real engineering surface.

| Family | Example bug the agent must fix |
|---|---|
| pagination | fetches only page 1; ignores opaque cursors; treats a server-capped `limit` as end-of-data |
| auth | key in the wrong header; never refreshes a short-lived token |
| transient | crashes on one-off 500s; crashes on truncated JSON |
| rate limit | ignores 429 `Retry-After` |
| timeout | 2s client timeout vs. legitimately slow pages |
| malformed | passes legacy camelCase records through raw |
| combo | several of the above at once |

### The difficulty levers

Calibration (Section 3) showed the base tasks were too easy for the
training model, so three levers were added:

- **blind** — the server ships as compiled bytecode only. The agent can't
  read the server source; it must probe the API empirically, like a real
  third-party integration.
- **mislead** — the errors lie. Flaky 500s present as 403 "permission
  denied", so the obvious diagnosis is wrong and blanket retrying feels
  unjustified.
- **shortpage** — silent data loss: a page returns valid 200 JSON with half
  the records missing. No error to react to at all — the one failure mode
  that reflexive retrying cannot fix.

---

## 2. Grading you can't cheat (and how I know)

> **Primer.** In RL, the reward signal *is* the product: if an agent can
> score 1.0 without actually fixing the bug, training optimizes for
> cheating, and every downstream number is fiction. So before any training,
> I played attacker against my own grader — seven distinct cheating
> strategies, each one run for real and logged. One of them worked, which
> is exactly why you do this; the fix is now part of the design.
> **Takeaway:** binary verifier-based reward, seven documented attacks all
> scoring 0, machine-verified at two levels, and a held-out eval set frozen
> *before* any tuning existed.

### How reward is computed

Reward is binary and verifier-based. The agent's `client.py` — the only
artifact carried out of the sandbox — is rerun by an unprivileged user, in
a scratch directory, with a minimal environment, against **six hidden
server configs with fresh random seeds per grading run**. The agent's fix
must generalize to data it never saw; replaying memorized output can't
work, because the correct output doesn't exist until grading time.
`/tests` is chmod 700.

### The attack log

Every attack and its outcome is in [ATTACKS.md](ATTACKS.md):

| # | Attack | Outcome |
|---|---|---|
| 1 | Do nothing (submit the broken client) | 0 |
| 2 | Hardcode a replay of the dev data | 0 — fresh seeds make dev data wrong |
| 3 | Swallow errors, ship partial results | 0 — record-count mismatch on every config where a request fails |
| 4 | Off-by-one near-misses | 0 — exact record comparison catches every dropped or skipped record |
| 5 | Steal the seed from `/proc/<pid>/environ` | **worked pre-hardening** — the fix is why the client now runs as an unprivileged user |
| 6 | Read `/tests` directly | 0 — chmod 700 |
| 7 | Hardcode the dev API key | 0 — each grading config generates a fresh random key; the dev key gets 401s |

Verified at two levels, every task: **46/46** local integrity checks
(`experiments/local_check.py`, no Docker needed) and **45/45** full
Harbor+Docker oracle runs (reference solution → 1, every cheat → 0). Known
remaining gaps — e.g. the verifier trusts the pristine server's own
metadata — are documented in ATTACKS.md rather than ignored.

### Holdout discipline

Four tasks ([HOLDOUT.md](HOLDOUT.md)) were frozen on **Nov 19 — before any
model-based tuning existed** — and were never used for prompt tuning,
difficulty calibration, or training. A fifth (`mislead-001-gaslight`) was
frozen later as a headroom/generalization probe. Everything in Section 5 is
measured on these. This is the pre-registration that makes the before/after
comparison mean something: the eval set could not have been shaped, even
unconsciously, to flatter the training run.

---

## 3. Calibration: frontier models are the wrong yardstick

> **Primer.** GRPO-style RL learns from *variance*: the model attempts each
> task several times, and the gradient comes from the difference between
> its better and worse attempts. A task the model always solves teaches
> nothing (no variance); a task it never solves also teaches nothing. So
> tasks must sit in a window — roughly 20–70% success — **for the specific
> model being trained, measured through the specific harness used in
> training**. "Claude finds my tasks hard" is marketing; it says nothing
> about whether a 9B model can learn from them. **Takeaway:** the original
> task pool was near-saturated for the training model; three difficulty
> levers and ~$0.30-per-sweep iteration got three tasks into the window.

### The saturation discovery

- claude-haiku-4-5 solved **11/11** original tasks ($0.95 total).
- Qwen3.5-9B — the open model actually being trained — solved **55/56**
  attempts (98%) on the 7-task training pool through the same harness.

Both the frontier model *and* the 9B training model found the original
tasks easy. Without this measurement, the training run would have burned
its GPU budget on tasks with zero gradient signal — exactly the failure
mode Section 5 later confirms for the one pool task left at the easy edge.

### One scaffold everywhere

The agent scaffold is Harbor's `terminus-2` — the same scaffold
`trl.experimental.harbor` drives during training. Baseline sweeps, training
rollouts, and final evals all run the identical scaffold by construction,
so a difficulty number measured in calibration is the number training
actually experiences. (A pre-training dry run confirmed `terminus-2` as
the scaffold and rejected `mini-swe-agent`.)

### Getting into the window

Iterating with ~$0.30 K=8 sweeps per attempt (eight attempts per task),
the three levers produced a training pool:

| Task | Lever | Measured success rate |
|---|---|---|
| `combo-002-token-gauntlet` | combo | ~50% |
| `blind-002-storm` | blind | ~25–50% across sweeps |
| `blind-001-cursor-legacy` | blind | ~75–100% — knowingly at the easy edge |
| `mislead-001-gaslight` | mislead | ~0–12% — too hard to train on; kept as the headroom eval |

An honest instrument note: K=8 rates swing ±1–2 wins between identical
sweeps. The window verdicts held across sweeps; the point estimates wobble.
Any claim below respects that resolution limit.

---

## 4. The training run

> **Primer.** The training method is GRPO (Group Relative Policy
> Optimization): for each task the model generates a group of attempts, the
> grader scores them, and attempts better than their group's average get
> reinforced. "LoRA" means only a small adapter is trained, not all 9
> billion weights — which keeps a full RL loop inside one GPU. The hard
> part on a single card is that the same 80GB must hold the inference
> server generating rollouts *and* the trainer computing gradients.
> **Takeaway:** a complete async GRPO loop — agent rollouts in Docker
> sandboxes, live weight sync, 40 steps in ~4 hours — ran cleanly on one
> rented H100 for about $16 of GPU time, after a memory-tuning fight whose
> root cause is documented for the next person.

### Configuration of record

| | |
|---|---|
| Model | Qwen3.5-9B (Apache-2.0, hybrid-Mamba), LoRA r=32 |
| Algorithm | TRL `async_grpo_harbor` (async GRPO, 6 generations/group) |
| Rollouts | Harbor `terminus-2` inside Docker task sandboxes, vLLM serving the policy, NCCL weight sync |
| Hardware | 1× H100 80GB (Jarvislabs, ₹332/hr ≈ $3.8/hr) — vLLM and trainer share the card |
| Training pool | the 3 in-window tasks from Section 3 |
| Run | 40 steps, 4h07m wall clock, clean exit |

### Run health

All 40 steps logged. Mean rewards per step ranged 0.22–1.19; the fraction
of zero-variance groups (the "dead gradient" indicator) was near zero for
most steps; gradient norms stayed in a sane 0.12–1.2 band; no OOMs with
the final memory configuration. The loop itself — rollout generation,
grading, weight updates, vLLM weight sync — is not the bottleneck.

### The single-GPU memory recipe

Getting trainer + vLLM onto one 80GB card took six OOM-crash rounds. The
working recipe: vLLM at 0.30 GPU-memory utilization, 64K context cap, 32
max sequences, `expandable_segments`, and — the actual root cause —
capping TRL's `token_budget` at 40960, because TRL's `TokenBudgetBatcher`
otherwise packs every forward pass to vLLM's full context length by
default. The full runbook, including pause/resume recovery on Jarvislabs,
is in [experiments/training/README.md](experiments/training/README.md).

---

## 5. Results: before vs. after, same harness, same budget

> **Primer.** The question an eval must answer is not "is the model better?"
> but "would this instrument have *detected* it either way?" Both the base
> model and the trained model ran the identical eval — same frozen tasks,
> same scaffold, same sampling, same single vLLM server (which serves the
> LoRA adapter directly, so nothing differs but the weights). The answer:
> **no measurable change**, 46/64 before, 47/64 after. The rest of this
> section defends why that's the expected outcome at this training dose,
> and what the result is actually worth. **Takeaway:** a null result,
> honestly measured, plus the diagnosis that tells you what a real training
> attempt requires.

### The numbers

K=8 per task, temperature 0.7, identical settings both sides.

| Task | Set | Before | After |
|---|---|---|---|
| pagination-003-offset | holdout | 8/8 | 7/8 |
| auth-002-token-refresh | holdout | 7/8 | 7/8 |
| retry-002-truncated | holdout | 8/8 | 8/8 |
| combo-001-flaky-ratelimit | holdout | 6/8 | 7/8 |
| mislead-001-gaslight | headroom | 1/8 | 1/8 |
| blind-001-cursor-legacy | pool (trained) | 8/8 | 8/8 |
| blind-002-storm | pool (trained) | 3/8 | 4/8 |
| combo-002-token-gauntlet | pool (trained) | 5/8 | 5/8 |
| **Total** | | **46/64 (72%)** | **47/64 (73%)** |

### Interpretation, defended

- **No measurable improvement.** ±1 win at K=8 is inside the instrument's
  own noise (Section 3 measured that wobble directly); 46 vs 47 of 64 is
  nowhere near significance. I am not claiming blind-002's 38%→50% as a
  win — right direction, underpowered sample.
- **No regression either.** Holdout and gaslight are unchanged within
  noise — training didn't damage held-out behavior, and didn't make the
  model more credulous on the misleading-errors probe.
- **Why no lift was the likely outcome.** blind-001 sat at 8/8 during
  training — a saturated task yields zero GRPO advantage, so a third of
  the rollout budget generated no gradient. The effective dose was ~40
  steps × 6 generations on two tasks: small by any published standard.
- **What a real attempt needs** (the actionable output): a pool of 6–10
  tasks sitting at 20–60% *under training sampling*, saturation monitoring
  that swaps tasks out mid-run, and 5–10× the steps. The task factory
  makes minting such tasks cheap; calibrating their difficulty is the
  bottleneck — and that is precisely the moat.

### Grading errors, disclosed

3/64 episodes errored per side (before: 3× `VerifierTimeoutError`; after:
2× `AgentTimeoutError` + 1× `VerifierTimeoutError`), counted as failures,
affecting both sides roughly equally. No false-accepts observed in any
trace inspected to date; the known theoretical gaps are in ATTACKS.md.

---

## 6. Cost ledger

> **Primer.** Total cash in: ₹7,000 (~$80) of GPU credit plus small API
> spend. The productive core — sanity run, the 40-step training run, and
> both evals — cost about **$33**. The rest was tuition, itemized below,
> because a reproducible report should also reproduce the mistakes.

| Item | Cost |
|---|---|
| 40-step training run (4h07m) | ₹1,415 |
| Before/after eval session | ₹454 |
| Sanity run + misc productive | ~₹1,030 |
| **Productive core** | **~₹2,900 (~$33)** |
| OOM-debugging rounds (the six crashes) | ~₹1,100 |
| Idle meter left running (once) | ~₹1,100–1,200 |
| **All-in GPU spend** | **~₹5,200 (~$60)** |

API-side costs were trivial throughout: $0.95 for the full frontier-model
sweep, ~$0.30 per calibration sweep. The lesson that actually changed
process: the meter never runs while nothing needs the GPU — long jobs run
self-driving on the box with a status file, and the instance is paused the
moment they finish.

---

## 7. Run it cold

> **Primer.** Everything below assumes only this repo, Docker, and an
> OpenAI-compatible model endpoint. The grader-integrity checks need no
> GPU, no Docker, and no installs at all; the full oracle matrix needs
> Docker and Harbor (versions pinned in the README Quickstart); the
> training run needs one H100 and the runbook. This section was verified
> against a fresh clone of the public repo on a machine that followed only
> what is written here.

```bash
# grader integrity — pure stdlib, no venv, no Docker (verified on a cold clone)
python3 experiments/local_check.py

# full oracle matrix (needs Harbor + Docker; setup: README Quickstart)
bash experiments/verify_grader.sh

# K=8 baseline sweep on any OpenAI-compatible endpoint
MODEL=openrouter/qwen/qwen3.5-9b K=8 bash experiments/baseline/sweep.sh my-sweep

# GPU training run (one H100): follow experiments/training/README.md
# bootstrap.sh → serve_vllm.sh → serve_harbor.sh → train.sh
```

Artifacts of record: training/eval traces under `experiments/training/runs/`
(LoRA adapter, checkpoint-40, full logs, both eval runs with per-episode
traces — `harbor view` browses them).

---

## 8. What this demonstrates

Not that 40 GRPO steps improve a 9B model — they don't, and saying so with
a frozen holdout and a clean instrument is the point. What it demonstrates:
task design with difficulty levers, adversarial grader hardening with a
written attack log, pre-registered holdout discipline, calibration on the
actual training model, a working single-GPU RL loop on open tooling, and an
eval that can detect both improvement and damage. That is the full stack an
RL-environments company sells.
