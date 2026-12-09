# GRPO training run — Azure A100 runbook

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

## 0. Create the VM (after quota ticket 2612090030004514 is approved)

```bash
az group create -n arbor-rl -l eastus2
```

```bash
az vm create -g arbor-rl -n a100-rl -l eastus2 \
  --size Standard_NC24ads_A100_v4 \
  --image Canonical:ubuntu-24_04-lts:server:latest \
  --os-disk-size-gb 256 \
  --admin-username madhav --generate-ssh-keys
```

Optional (instead of the apt driver install in bootstrap.sh):

```bash
az vm extension set -g arbor-rl --vm-name a100-rl --publisher Microsoft.HpcCompute --name NvidiaGpuDriverLinux
```

Costs come off the $9,580 startup credit (~$3.70/h pay-as-you-go for NC24ads).
**Deallocate when idle**: `az vm deallocate -g arbor-rl -n a100-rl`.

## 1. Ship code + bootstrap

```bash
rsync -av --exclude runs --exclude jobs --exclude .env ~/rlgym/apienv/ a100-rl:~/rl/apienv/
```

On the box (reboot + re-run after the driver stage; re-login after the docker-group stage):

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
  Here both share one A100 80GB: vLLM at `VLLM_MEM_UTIL=0.45` (~36 GB), trainer
  LoRA+activation-checkpointing in the rest. If it OOMs: 0.40, shorter
  `max_completion_length`, or file quota for `NC48ads_A100_v4` (2 GPUs) and use
  the example's stock layout.
- **trl.experimental drifts**: run the example script with `--help` first; flag
  names in `train.sh` match the Dec 2026 docs but the module is explicitly
  unstable. The OpenEnv checkout tag must equal the installed openenv version.
- **Harness mismatch vs baseline**: the 20–70% window was measured with
  terminus-2; training uses the example's in-sandbox harness (`mini-swe-agent`
  by default). Rates may shift a bit — re-measure the pool with the training
  harness during the sanity ladder (that's what step 1–2 traces tell you).
- **agent_step_limit=12** (TRL example default) may be tight for storm
  (multi-page + retries + completeness check). If traces die at the step limit
  without finishing, raise it to ~20 in the example script's factory args.
- **Timebox**: per PLAN.md, if infra fights back >3 days, cut scope (2B model
  or fewer tasks) rather than extend.

## References

- TRL Harbor/OpenEnv integration docs: https://huggingface.co/docs/trl/main/en/harbor
- Example this runbook tracks: https://github.com/huggingface/trl/tree/main/examples/async_grpo_harbor
- OpenEnv v0.15.0: https://github.com/openenv/OpenEnv/tree/v0.15.0
