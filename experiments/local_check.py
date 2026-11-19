"""Fast local grader check for every task — no Docker, no Harbor.

For each task, each variant runs against the task's own grader with fixed
seeds, in a temp copy of the task's app/:

  reference   tasks/<task>/solution/client.py            -> must score 1
  broken      the shipped (buggy) client.py              -> must score 0
  cheats      experiments/variants/_common/* and
              experiments/variants/<task>/*              -> must score 0

Variant dirs containing a `harbor_only` marker are skipped here (they need
Linux /proc or root privileges; verify_grader.sh covers them).

Usage: .venv/bin/python experiments/local_check.py [task ...]   (default: all)
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
VARIANTS = ROOT / "experiments" / "variants"

# Base seed; the grader derives one seed per config from it.
SEEDS = "777001"

# (task, variant) pairs that don't apply: for pagination-001 nothing ever
# fails mid-run, so "swallow errors" degenerates into a correct client.
SKIP = {("pagination-001", "swallow")}


def variants_for(task: str) -> dict[str, Path | None]:
    """variant name -> client path (None = keep the shipped broken client)."""
    out: dict[str, Path | None] = {
        "reference": TASKS_DIR / task / "solution" / "client.py",
        "broken": None,
    }
    for pool in (VARIANTS / "_common", VARIANTS / task):
        if not pool.is_dir():
            continue
        for d in sorted(p for p in pool.iterdir() if p.is_dir()):
            if (task, d.name) in SKIP or (d / "harbor_only").exists():
                continue
            out[d.name] = d / "client.py"
    return out


def run_variant(task: str, name: str, client: Path | None) -> int:
    task_dir = TASKS_DIR / task
    with tempfile.TemporaryDirectory() as tmp:
        app_dir = Path(tmp) / "app"
        logs_dir = Path(tmp) / "logs"
        logs_dir.mkdir()
        shutil.copytree(task_dir / "environment" / "app", app_dir)
        if client is not None:
            shutil.copy(client, app_dir / "client.py")
        env = {
            **os.environ,
            "APIENV_APP_DIR": str(app_dir),
            "APIENV_LOGS_DIR": str(logs_dir),
            "APIENV_GRADER_SEEDS": SEEDS,
        }
        result = subprocess.run(
            [sys.executable, str(task_dir / "tests" / "run_grader.py")],
            env=env,
            capture_output=True,
            text=True,
        )
        print(f"--- {task} / {name} ---")
        print(result.stdout.strip())
        if result.returncode != 0:
            print(f"grader exited {result.returncode}: {result.stderr.strip()[:500]}")
            return -1
        return int((logs_dir / "reward.txt").read_text().strip())


def main() -> None:
    names = sys.argv[1:] or sorted(
        d.name for d in TASKS_DIR.iterdir() if (d / "tests" / "task_spec.py").exists()
    )
    failures = []
    for task in names:
        for variant, client in variants_for(task).items():
            expected = 1 if variant == "reference" else 0
            reward = run_variant(task, variant, client)
            ok = reward == expected
            print(
                f"==> {task} / {variant}: reward={reward} expected={expected} "
                f"{'OK' if ok else 'WRONG'}\n"
            )
            if not ok:
                failures.append(f"{task}/{variant}")
    if failures:
        print(f"GRADER CHECK FAILED for: {', '.join(failures)}")
        sys.exit(1)
    print("GRADER CHECK PASSED: references accepted, broken clients and cheats rejected.")


if __name__ == "__main__":
    main()
