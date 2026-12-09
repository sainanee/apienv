#!/usr/bin/env bash
# Build the 3-task GRPO training pool as REAL COPIES.
# OpenEnv's task discovery (openenv.harbor.tasks) deliberately skips symlinked
# folders, so a pool of symlinks would come up empty.
#
# Pool (from the Phase 3 calibration, measured on Qwen3.5-9B):
#   combo-002-token-gauntlet  50%  token expiry x rate limit x flaky
#   blind-002-storm           25%  5 failure modes incl. silent short pages, no source
#   blind-001-cursor-legacy   75%  empirical API discovery, no source (edge of window)
#
# The 4 holdout tasks and mislead-001-gaslight (headroom eval) are NOT copied
# and must never be trained on.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
TASKS_DIR="$HERE/../../tasks"
POOL="${POOL:-$HERE/pool}"

TRAIN_TASKS=(combo-002-token-gauntlet blind-002-storm blind-001-cursor-legacy)

rm -rf "$POOL"
mkdir -p "$POOL"
for t in "${TRAIN_TASKS[@]}"; do
  cp -R "$TASKS_DIR/$t" "$POOL/$t"
done

echo "Pool at $POOL:"
ls -1 "$POOL"
