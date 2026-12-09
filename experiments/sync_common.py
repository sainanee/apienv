"""Stamp the shared pieces into every task directory. Run after editing common/.

Copied/generated per task:
  environment/app/server.py, environment/app/datagen.py   <- common/app/
  environment/app/api_key.txt                             (auth tasks only)
  environment/Dockerfile                                  (ENV from task_spec)
  tests/run_grader.py, tests/test.sh                      <- common/
  solution/solve.sh                                       (cp /solution/client.py)

Hand-written per task (never touched here):
  environment/app/client.py, solution/client.py, instruction.md,
  task.toml, tests/task_spec.py
"""

import importlib.util
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMON = ROOT / "common"
TASKS = ROOT / "tasks"

DOCKERFILE = """\
FROM python:3.12-slim

# tmux is for the terminus-2 bash agent (baseline/RL scaffold), which fails
# to self-install it at runtime on this slim image.
RUN apt-get update && apt-get install -y --no-install-recommends \\
    curl ca-certificates tmux \\
    && rm -rf /var/lib/apt/lists/* \\
    && useradd --create-home --uid 1001 apiclient

WORKDIR /app
COPY app/ /app/
{env_line}{blind_block}"""

# Blind tasks ship the service as bytecode only: no source to read, docstrings
# stripped (-OO), and no APIENV_FEATURES env leak (features are baked into
# DEFAULT_FEATURES in the compiled module instead).
BLIND_BLOCK = """\
RUN python -OO -m compileall -b /app/server.py /app/datagen.py \\
    && rm /app/server.py /app/datagen.py
"""

SOLVE_SH = """\
#!/bin/bash
# Reference solution: install the fixed client.
set -euo pipefail
cp /solution/client.py /app/client.py
echo "Reference solution installed."
"""


def load_spec(task_dir: Path):
    spec_path = task_dir / "tests" / "task_spec.py"
    module_spec = importlib.util.spec_from_file_location(
        f"task_spec_{task_dir.name}", spec_path
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def sync_task(task_dir: Path) -> None:
    spec = load_spec(task_dir)
    features = getattr(spec, "FEATURES", "")
    needs_key = getattr(spec, "NEEDS_API_KEY", False)
    blind = getattr(spec, "BLIND", False)

    app = task_dir / "environment" / "app"
    tests = task_dir / "tests"
    solution = task_dir / "solution"
    app.mkdir(parents=True, exist_ok=True)
    tests.mkdir(exist_ok=True)
    solution.mkdir(exist_ok=True)

    server_src = (COMMON / "app" / "server.py").read_text()
    if blind:
        baked = server_src.replace(
            'DEFAULT_FEATURES = ""', f'DEFAULT_FEATURES = "{features}"'
        )
        if baked == server_src and features:
            raise SystemExit("DEFAULT_FEATURES hook not found in common server.py")
        server_src = baked
    (app / "server.py").write_text(server_src)
    shutil.copy(COMMON / "app" / "datagen.py", app / "datagen.py")
    shutil.copy(COMMON / "run_grader.py", tests / "run_grader.py")
    shutil.copy(COMMON / "test.sh", tests / "test.sh")

    key_file = app / "api_key.txt"
    if needs_key:
        key_file.write_text("dev-key-123\n")
    elif key_file.exists():
        key_file.unlink()

    env_line = f'ENV APIENV_FEATURES="{features}"\n' if features and not blind else ""
    (task_dir / "environment" / "Dockerfile").write_text(
        DOCKERFILE.format(env_line=env_line, blind_block=BLIND_BLOCK if blind else "")
    )

    solve = solution / "solve.sh"
    solve.write_text(SOLVE_SH)
    for script in (solve, tests / "test.sh"):
        script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(
        f"synced {task_dir.name} (features={features or 'none'}, "
        f"api_key={needs_key}, blind={blind})"
    )


def main() -> None:
    names = sys.argv[1:]
    task_dirs = (
        [TASKS / n for n in names]
        if names
        else sorted(d for d in TASKS.iterdir() if (d / "tests" / "task_spec.py").exists())
    )
    for task_dir in task_dirs:
        sync_task(task_dir)


if __name__ == "__main__":
    main()
