#!/usr/bin/env bash
# Terminal/tmux window 3: the GRPO trainer.
#
# Runs TRL's own example script (examples/async_grpo_harbor/async_grpo_harbor.py
# in the TRL checkout) rather than a copy, so we track the API it was written
# against. On first run do:  python .../async_grpo_harbor.py --help
# and confirm the flags below still exist (trl.experimental may drift).
#
# Knobs worth knowing (edit the TRL script if not exposed as flags):
#   agent_step_limit=12   steps the in-sandbox agent gets; raise to ~20 if
#                         traces die at the limit on storm (multi-page + retries)
#   num_tasks (default 32) is capped by the pool size (3)
#   reward: default example reward = verifier score (our 1/0) plus a small
#           tool-economy bonus only when the task is solved - fine as-is
set -euo pipefail
source "$(dirname "$0")/env.sh"

CUDA_VISIBLE_DEVICES=0 python "$TRL_DIR/examples/async_grpo_harbor/async_grpo_harbor.py" \
  --server http://localhost:8200 \
  --vllm-url http://localhost:8000 \
  --model "$MODEL" \
  --split "$POOL" \
  --sandbox docker \
  --lora-r 32 \
  --learning-rate 1e-5 \
  --max-steps "${MAX_STEPS:-50}"
