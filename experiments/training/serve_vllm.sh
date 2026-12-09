#!/usr/bin/env bash
# Terminal/tmux window 1: vLLM server (rollout inference + NCCL weight sync).
#
# Single-GPU layout: trainer and vLLM share the one A100 80GB, so vLLM gets
# ~45% of VRAM (~36 GB: 9B bf16 weights ~19 GB + KV cache). The trainer (LoRA,
# activation checkpointing) takes the rest. If either side OOMs, drop
# VLLM_MEM_UTIL to 0.40, or fall back to the 2-GPU layout in the README.
set -euo pipefail
source "$(dirname "$0")/env.sh"

CUDA_VISIBLE_DEVICES=0 \
VLLM_SERVER_DEV_MODE=1 \
VLLM_ALLOW_RUNTIME_LORA_UPDATING=1 \
vllm serve "$MODEL" \
  --gpu-memory-utilization "${VLLM_MEM_UTIL:-0.45}" \
  --host 0.0.0.0 --port 8000 \
  --enable-auto-tool-choice --tool-call-parser qwen3_xml \
  --reasoning-parser qwen3 \
  --default-chat-template-kwargs '{"enable_thinking": false}' \
  --logprobs-mode processed_logprobs \
  --return-tokens-as-token-ids \
  --weight-transfer-config '{"backend":"nccl"}' \
  --enable-lora --max-lora-rank 32 --max-loras 6
