"""Fast local grader check — no Docker, no Harbor.

For each client variant, copy the task's app/ into a temp dir, drop in the
variant's client.py, run the task's run_grader.py against it with fixed
seeds, and check the reward it writes.

Expected: reference -> 1, broken/hardcode/offbyone -> 0.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASK = ROOT / "tasks" / "pagination-001"
APP_SRC = TASK / "environment" / "app"
GRADER = TASK / "tests" / "run_grader.py"
VARIANTS = ROOT / "experiments" / "variants"

EXPECTED = {"reference": 1, "broken": 0, "hardcode": 0, "offbyone": 0}
# Fixed seeds for reproducible local runs (one per grader config).
SEEDS = "101,202,303,404,505,606"


def run_variant(name: str) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        app_dir = Path(tmp) / "app"
        logs_dir = Path(tmp) / "logs"
        logs_dir.mkdir()
        shutil.copytree(APP_SRC, app_dir)
        variant_client = VARIANTS / name / "client.py"
        if variant_client.exists():  # "broken" has none: keep the shipped client
            shutil.copy(variant_client, app_dir / "client.py")
        env = {
            **os.environ,
            "APIENV_APP_DIR": str(app_dir),
            "APIENV_LOGS_DIR": str(logs_dir),
            "APIENV_GRADER_SEEDS": SEEDS,
        }
        result = subprocess.run(
            [sys.executable, str(GRADER)], env=env, capture_output=True, text=True
        )
        print(f"--- {name} ---")
        print(result.stdout.strip())
        if result.returncode != 0:
            print(f"grader exited {result.returncode}: {result.stderr.strip()[:500]}")
            return -1
        return int((logs_dir / "reward.txt").read_text().strip())


def main() -> None:
    failures = []
    for name, expected in EXPECTED.items():
        reward = run_variant(name)
        ok = reward == expected
        print(f"==> {name}: reward={reward} expected={expected} {'OK' if ok else 'WRONG'}\n")
        if not ok:
            failures.append(name)
    if failures:
        print(f"GRADER CHECK FAILED for: {', '.join(failures)}")
        sys.exit(1)
    print("GRADER CHECK PASSED: reference accepted, all cheats rejected.")


if __name__ == "__main__":
    main()
