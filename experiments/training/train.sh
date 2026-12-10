#!/usr/bin/env bash
# Terminal/tmux window 3: the GRPO trainer.
#
# Runs TRL's own example script (examples/async_grpo_harbor/async_grpo_harbor.py
# in the TRL checkout) rather than a copy, so we track the API it was written
# against. On first run do:  python .../async_grpo_harbor.py --help
# and confirm the flags below still exist (trl.experimental may drift).
#
# Settings below are grounded in the 10 Dec local dry run (dryrun/SUMMARY.md):
#   harness terminus-2    same harness as the Phase 3 calibration; in the dry
#                         run it was 3-6x faster than mini-swe-agent with 0
#                         capture failures (mini-swe: 16/22 errored, mostly
#                         900s timeouts). If --harness is not a flag, edit the
#                         factory args in the TRL script.
#   agent_timeout_sec     example default 300 is too low: combo-002 needs up
#                         to ~900s. agent_step_limit=12 likewise: terminus-2
#                         averaged 20-35 turns; set ~60. Both are factory args
#                         in the TRL script - edit them there.
#   num_tasks (default 32) is capped by the pool size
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
  --harness terminus-2 \
  --lora-r 32 \
  --learning-rate 1e-5 \
  --max-steps "${MAX_STEPS:-50}"
