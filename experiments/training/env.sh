# Shared settings for the GPU training box. Source this from the other scripts.
# Layout on the box: everything lives under $WORK.
export WORK="${WORK:-$HOME/rl}"
export TRL_DIR="$WORK/trl"
export OPENENV_DIR="$WORK/trl/OpenEnv"
export VENV="$WORK/.venv"

export MODEL="${MODEL:-Qwen/Qwen3.5-9B}"
export POOL="${POOL:-$WORK/apienv/experiments/training/pool}"

# The OpenEnv wheel does not package harbor_env.harness; it is imported from the
# OpenEnv checkout (pinned to the same tag as the installed openenv package).
export PYTHONPATH="$OPENENV_DIR/envs${PYTHONPATH:+:$PYTHONPATH}"

if [ -f "$VENV/bin/activate" ]; then
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
fi
