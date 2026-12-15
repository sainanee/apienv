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

# --expose direct: sandboxes reach the capture proxy on the host directly.
# The default (gradio) opens an frp share tunnel to an external server, which
# is pointless on a single box and hard-fails when that server is unreachable
# (bit us 15 Dec). terminus-2 runs host-side and needs no public URL at all.
MAX_CONCURRENT_ENVS="${MAX_CONCURRENT_ENVS:-9}" \
openenv harbor serve \
  --dataset "$POOL" \
  --expose direct \
  --port 8200 --capture-port 8300
