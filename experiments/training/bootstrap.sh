#!/usr/bin/env bash
# One-time setup for the Azure NC24ads_A100_v4 box (Ubuntu 24.04).
# Run as the admin user: bash bootstrap.sh
# Safe to re-run; each stage checks before acting.
set -euo pipefail

WORK="${WORK:-$HOME/rl}"
mkdir -p "$WORK"

echo "== base packages =="
sudo apt-get update -y
sudo apt-get install -y build-essential git tmux curl ca-certificates python3.12-venv

echo "== NVIDIA driver =="
if ! command -v nvidia-smi >/dev/null 2>&1; then
  # Alternative: the Azure NvidiaGpuDriverLinux VM extension (see README).
  sudo apt-get install -y ubuntu-drivers-common
  sudo ubuntu-drivers install --gpgpu
  echo ">>> Driver installed. REBOOT NOW (sudo reboot), then re-run bootstrap.sh. <<<"
  exit 0
fi
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

echo "== Docker =="
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi
if ! id -nG "$USER" | grep -qw docker; then
  sudo usermod -aG docker "$USER"
  echo ">>> Added $USER to the docker group. Log out/in (or run: newgrp docker), then re-run. <<<"
  exit 0
fi
docker info >/dev/null

echo "== Python env (TRL main + OpenEnv v0.15.0, per TRL's async_grpo_harbor example) =="
cd "$WORK"
[ -d trl ] || git clone https://github.com/huggingface/trl
cd trl
# The example requires harbor_env.harness from an OpenEnv checkout on the SAME tag
# as the installed openenv package (the wheel doesn't ship it).
[ -d OpenEnv ] || git clone --depth 1 --branch v0.15.0 https://github.com/openenv/OpenEnv.git OpenEnv

if [ ! -d "$WORK/.venv" ]; then
  python3.12 -m venv "$WORK/.venv"
fi
# shellcheck disable=SC1091
source "$WORK/.venv/bin/activate"
pip install -U pip
pip install -e ".[peft,vllm]" trackio datasets "openenv[harbor]==0.15.0" kernels
# Harbor CLI for the before/after holdout evals (same version as used locally).
pip install "harbor==0.26.0"
pip freeze > "$WORK/requirements.lock"

echo "== sanity =="
PYTHONPATH="$WORK/trl/OpenEnv/envs" python - <<'EOF'
import importlib
for m in ("trl", "vllm", "openenv", "harbor_env.harness", "peft"):
    importlib.import_module(m)
    print("ok", m)
from trl.experimental.async_grpo.openenv_harness import HarnessAsyncGRPOTrainer  # noqa: F401
print("ok HarnessAsyncGRPOTrainer")
EOF

echo
echo "Bootstrap complete. Lockfile: $WORK/requirements.lock"
echo "Next: rsync the apienv/ tree to $WORK/apienv, then follow experiments/training/README.md."
