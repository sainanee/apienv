#!/usr/bin/env bash
# Phase 3 baseline: measure the base model's success rate on the 7-task
# training pool (holdout excluded) through the SAME scaffold training will
# use — Harbor's terminus-2 bash agent against an OpenAI-compatible
# endpoint, which is what trl.experimental.harbor drives during GRPO.
#
# Usage:
#   MODEL=openrouter/qwen/qwen3-8b ./experiments/baseline/sweep.sh [job-name]
#
# Env knobs (all optional except MODEL):
#   MODEL      litellm model name, e.g. openrouter/qwen/qwen3-8b,
#              together_ai/Qwen/Qwen3-8B, hosted_vllm/Qwen/Qwen3-8B,
#              anthropic/claude-haiku-4-5 (smoke test only)
#   API_BASE   endpoint URL for self-hosted vllm (omit for openrouter/together)
#   K          attempts per task (default 8 -> 56 episodes)
#   MAX_TURNS  agent turn cap (default 25, same as the haiku sweep)
#   TEMP       sampling temperature (default 0.7 for pass@k diversity)
#   ENV_FILE   .env with the API key (default .env; needs OPENROUTER_API_KEY /
#              TOGETHERAI_API_KEY / ANTHROPIC_API_KEY matching MODEL's prefix)
#   CONCURRENCY  concurrent trials (default 4)
set -euo pipefail
cd "$(dirname "$0")/../.."

MODEL="${MODEL:?set MODEL, e.g. MODEL=openrouter/qwen/qwen3-8b}"
K="${K:-8}"
MAX_TURNS="${MAX_TURNS:-25}"
TEMP="${TEMP:-0.7}"
ENV_FILE="${ENV_FILE:-.env}"
JOB_NAME="${1:-baseline-$(date +%Y%m%d-%H%M%S)}"

# Training pool = all 11 tasks minus the frozen holdout (HOLDOUT.md).
TASKS=(
  pagination-001
  pagination-002-cursor
  auth-001-key-header
  retry-001-flaky
  ratelimit-001-burst
  timeout-001-slow
  malformed-001-legacy
)

# -p takes ONE path: the dataset dir; tasks are picked with -i globs.
args=(-p tasks)
for t in "${TASKS[@]}"; do args+=(-i "*$t*"); done
if [[ -n "${API_BASE:-}" ]]; then args+=(--ak "api_base=$API_BASE"); fi

# Cap output tokens: terminus otherwise requests up to the full context
# window per call, which trips OpenRouter's in-flight credit reserve.
.venv/bin/harbor run "${args[@]}" \
  -a terminus-2 -m "$MODEL" \
  --env-file "$ENV_FILE" \
  --ak "max_turns=$MAX_TURNS" \
  --ak "temperature=$TEMP" \
  --ak "llm_call_kwargs={\"max_tokens\": ${MAX_TOKENS:-8192}}" \
  -k "$K" -n "${CONCURRENCY:-4}" \
  -o ./runs --job-name "$JOB_NAME"

.venv/bin/python experiments/baseline/summarize.py "runs/$JOB_NAME"
