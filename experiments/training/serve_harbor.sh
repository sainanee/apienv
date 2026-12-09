#!/usr/bin/env bash
# Terminal/tmux window 2: OpenEnv Harbor server (owns the task dataset and the
# Docker sandboxes; the trainer talks to it over HTTP).
#
# MAX_CONCURRENT_ENVS must be >= max_concurrent_rollouts + 1 (the +1 is the
# trainer's metadata connection). Default rollout concurrency is 8 -> 9.
# The docker sandbox backend needs this user in the docker group (bootstrap.sh).
set -euo pipefail
source "$(dirname "$0")/env.sh"

[ -d "$POOL/combo-002-token-gauntlet" ] || { echo "Pool missing - run make_pool.sh first"; exit 1; }

MAX_CONCURRENT_ENVS="${MAX_CONCURRENT_ENVS:-9}" \
openenv harbor serve \
  --dataset "$POOL" \
  --port 8200 --capture-port 8300
