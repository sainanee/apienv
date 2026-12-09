# Phase 3 baseline — base-model calibration sweep

Measures the small open model (the one GRPO will train) on the 7-task
training pool, through the **same scaffold training uses**: Harbor's
`terminus-2` bash agent hitting an OpenAI-compatible endpoint — the
external-agent pattern `trl.experimental.harbor` drives during rollouts.
The haiku sweep (STATUS.md) can't give the difficulty read, because the
20–70% RL window must be measured on the model being trained.

## Run it

```bash
# hosted 8B via OpenRouter (needs OPENROUTER_API_KEY in .env)
MODEL=openrouter/qwen/qwen3-8b ./experiments/baseline/sweep.sh qwen3-8b-baseline

# hosted via Together (needs TOGETHERAI_API_KEY in .env)
MODEL=together_ai/Qwen/Qwen3-8B ./experiments/baseline/sweep.sh

# self-hosted vllm (what the training box will look like)
MODEL=hosted_vllm/Qwen/Qwen3-8B API_BASE=http://<gpu-box>:8000/v1 ./experiments/baseline/sweep.sh
```

Defaults: `K=8` attempts × 7 tasks = 56 episodes, `MAX_TURNS=25`,
`TEMP=0.7`. The summary prints automatically; to re-summarize:

```bash
.venv/bin/python experiments/baseline/summarize.py runs/<job-name>
```

## Reading the result

- **20–70% success** on a task → usable GRPO signal, keep as-is.
- **>70%** → too easy for RL; make a harder variant (multi-bug combo,
  misleading errors, no server source).
- **<20%** → too hard; soften (clearer error messages, hints in
  instruction.md) or drop from the first run.

Holdout tasks (HOLDOUT.md) are never swept here and never tuned.

## Smoke test

`runs/terminus-smoke` — one terminus-2 + claude-haiku episode on
pagination-001 proving the agent loop + grader work end-to-end before an
open-model key is wired in:

```bash
MODEL=anthropic/claude-haiku-4-5 K=1 ./experiments/baseline/sweep.sh smoke
```
