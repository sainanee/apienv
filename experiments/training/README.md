# GRPO training run — GPU box runbook (Lambda H100 / Azure A100)

One small GRPO run on the 3-task in-window pool (Phase 3 of the plan), using
TRL's Harbor integration. The scaffold is TRL's own `async_grpo_harbor` example
(the external-agent pattern: a bash harness agent runs *inside* the task
sandbox against our Harbor tasks, vLLM serves the policy, TRL trains on the
captured traces).

Stack (verified against TRL main docs + example, Dec 2026):
- TRL main (installed from source — the example lives in the checkout)
- OpenEnv **v0.15.0** (`openenv[harbor]==0.15.0`, needs vLLM >= 0.30)
- vLLM + NCCL weight sync, LoRA r=32 on `Qwen/Qwen3.5-9B`
- Sandbox backend: **docker** (local daemon; `e2b`/`modal` not needed)
- harbor 0.26.0 in the same venv for before/after evals

Key source facts (checked in OpenEnv v0.15.0 source):
- `--dataset` accepts a **local directory** of Harbor task dirs — no HF upload needed.
- Task discovery **skips symlinked folders** → the pool must be real copies (`make_pool.sh`).
- CLI sandbox values: `e2b | modal | docker`.

## 0. Create the box

**Primary: Lambda Cloud 1x H100 PCIe 80GB (~$3.79/h, per-minute billing).**
Azure denied A100 quota on the startup subscription (ticket 2612090030004514,
11 Dec: "capacity constraints … unable to approve for this subscription type").

1. In the Lambda console (cloud.lambda.ai): add the Mac's SSH public key, then
   launch `gpu_1x_h100_pcie` (any region with capacity; pick the biggest
   filesystem offered). Instances are full Ubuntu VMs, user `ubuntu`, with
   NVIDIA drivers + Docker preinstalled (bootstrap's driver/Docker stages
   self-skip).
2. Note the IP; `ssh ubuntu@<ip>` must work before proceeding.

**TERMINATE (not just stop) when idle** — Lambda bills while the instance
exists. Artifacts to keep (LoRA checkpoints, traces, eval JSONs) must be
rsync'd back to the Mac first; the filesystem dies with the instance unless a
persistent filesystem was attached at launch.

<details>
<summary>Azure fallback (if quota ever lands)</summary>

```bash
az group create -n arbor-rl -l eastus2
az vm create -g arbor-rl -n a100-rl -l eastus2 \
  --size Standard_NC24ads_A100_v4 \
  --image Canonical:ubuntu-24_04-lts:server:latest \
  --os-disk-size-gb 256 \
  --admin-username madhav --generate-ssh-keys
```

~$3.70/h off the startup credit. Deallocate when idle.
</details>

## 1. Ship code + bootstrap

```bash
rsync -av --exclude runs --exclude jobs --exclude .env ~/rlgym/apienv/ ubuntu@<ip>:~/rl/apienv/
```

On the box (on Lambda this runs straight through; on Azure, reboot + re-run
after the driver stage, re-login after the docker-group stage):

```bash
bash ~/rl/apienv/experiments/training/bootstrap.sh
```

## 2. Run order (one tmux window each)

```bash
bash ~/rl/apienv/experiments/training/make_pool.sh     # once
bash ~/rl/apienv/experiments/training/serve_vllm.sh    # window 1 — wait for "Uvicorn running"
bash ~/rl/apienv/experiments/training/serve_harbor.sh  # window 2
bash ~/rl/apienv/experiments/training/train.sh         # window 3
```

Sanity ladder before the real run:
1. `MAX_STEPS=2 bash train.sh` — proves the whole loop (rollout → verifier reward → update) end to end.
2. Read one captured trace; check the agent actually edits `/app/client.py` and the reward matches the verifier.
3. Then `MAX_STEPS=50 bash train.sh` (~15–25 h wall-clock; rollouts dominate).

## 3. Before/after eval (the deliverable)

The eval scaffold is the existing `experiments/baseline/sweep.sh` (terminus-2),
pointed at the local vLLM OpenAI endpoint instead of OpenRouter:

```bash
OPENAI_API_KEY=dummy API_BASE=http://localhost:8000/v1 \
MODEL=openai/Qwen/Qwen3.5-9B K=8 bash experiments/baseline/sweep.sh <job-name>
```

- **Before**: base model on the frozen holdout (pagination-003-offset,
  auth-002-token-refresh, retry-002-truncated, combo-001-flaky-ratelimit) +
  mislead-001-gaslight (headroom) + the 3-task pool.
- **After**: merge the LoRA (or serve with `--lora-modules`), re-run the exact
  same sweeps, same K, same configs. Compare with `summarize.py`.
- The interesting claims: pool improvement (did RL work), holdout transfer
  (does it generalize), and **storm→gaslight transfer** (shortpage mechanism
  learned on storm showing up on gaslight).

## 4. Known risks / knobs

- **Single-GPU squeeze**: TRL's example assumes 2 GPUs (vLLM on 0, trainer on 1).
  Here both share one 80GB card (H100 PCIe or A100): vLLM at
  `VLLM_MEM_UTIL=0.45` (~36 GB), trainer LoRA+activation-checkpointing in the
  rest. If it OOMs: 0.40, shorter `max_completion_length`, or a 2-GPU instance
  (Lambda `gpu_2x_h100_pcie` / Azure NC48ads) with the example's stock layout.
- **trl.experimental drifts**: run the example script with `--help` first; flag
  names in `train.sh` match the Dec 2026 docs but the module is explicitly
  unstable. The OpenEnv checkout tag must equal the installed openenv version.
- ~~Harness mismatch vs baseline~~ **resolved by the 10 Dec dry run**
  (`dryrun_sweep.sh`, results in dryrun/SUMMARY.md, run locally against
  OpenRouter Qwen3.5-9B): terminus-2 is a built-in OpenEnv seam, so training
  uses the same harness as the calibration and evals. K=8 rates under it:
  blind-001 **8/8**, storm **4/8**, combo-002 **6/8** (2 at the 900s cap) —
  ~25 pts above the Phase 3 calibration across the board (check sampling
  temperature / turn-limit defaults before the run). mini-swe-agent was
  rejected: 16/22 rollouts errored (900s timeouts, flaky model resolution),
  3–6× slower.
- **blind-001 at 8/8 gives GRPO zero advantage signal.** If it's still ~100%
  under training sampling, swap it out of the pool (make_pool.sh) and train
  on storm + combo-002 only.
- **Raise the example's factory args**: `agent_timeout_sec` 300 → ≥900
  (combo-002 legitimately needs it) and `agent_step_limit` 12 → ~60
  (terminus-2 averaged 20–35 turns on the pool).
- **Mac-Docker note (local dry runs only)**: `--expose direct` works for
  host-side harnesses (terminus-2) but in-sandbox harnesses can't reach the
  host's 127.0.0.1 capture proxy — use the default gradio tunnel. On the Linux
  VM this doesn't apply.
- **Timebox**: per PLAN.md, if infra fights back >3 days, cut scope (2B model
  or fewer tasks) rather than extend.

## What actually ran (15 Dec 2026, Jarvislabs 1× H100 80GB)

The run that completed: 40 steps, 4h07m, TRAIN_EXIT=0, artifacts in
`runs/gpu-40steps/` (final LoRA adapter + checkpoint-40 + all three logs).
Single-GPU memory config that fits vLLM + trainer together:

- vLLM: `VLLM_MEM_UTIL=0.30 VLLM_MAX_SEQS=32 VLLM_MAX_LEN=65536` (~24 GiB).
  Qwen3.5-9B is hybrid-Mamba: every decode seq needs a Mamba cache block, so
  max-num-seqs must be cut when mem-util is low.
- Trainer: `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, and —
  **box-local patch, not in this repo** — `token_budget=40960` inserted as the
  first arg of `AsyncGRPOConfig(...)` in the TRL checkout's
  `examples/async_grpo_harbor/async_grpo_harbor.py` (~line 315).
  `token_budget` defaults to vLLM's `max_model_len`; the TokenBudgetBatcher
  packs every forward pass to that budget regardless of `num_generations`, so
  at 65536 the trainer peaked ~55 GiB and OOM'd next to vLLM. Re-apply this
  patch after any fresh TRL checkout or box rebuild.
- Jarvislabs pause wipes everything outside `/home`: after each resume,
  reinstall python3.12 via deadsnakes PPA (venv symlinks break otherwise) and
  expect a new public IP + host key.

## References

- TRL Harbor/OpenEnv integration docs: https://huggingface.co/docs/trl/main/en/harbor
- Example this runbook tracks: https://github.com/huggingface/trl/tree/main/examples/async_grpo_harbor
- OpenEnv v0.15.0: https://github.com/openenv/OpenEnv/tree/v0.15.0
