"""Grader for pagination-001.

For each of several hidden server configurations (page size, record count,
fresh seed), this script:

  1. starts a pristine server (from the environment image, not agent-touched)
     with that configuration,
  2. runs the agent's /app/client.py against it (the only agent file that is
     collected into this verifier container),
  3. compares the records the client wrote to /app/output.json against the
     exact ground truth for that server.

Reward 1.0 only if every configuration matches exactly; otherwise 0.0.

Seeds are drawn fresh per grading run (overridable with APIENV_GRADER_SEEDS,
a comma-separated list, for deterministic replay). The seeds used are logged.

Paths are overridable for local (non-Harbor) testing:
  APIENV_APP_DIR   default /app
  APIENV_LOGS_DIR  default /logs/verifier
"""

import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request

APP_DIR = os.environ.get("APIENV_APP_DIR", "/app")
LOGS_DIR = os.environ.get("APIENV_LOGS_DIR", "/logs/verifier")

sys.path.insert(0, APP_DIR)
from datagen import generate_records  # noqa: E402  (pristine copy from the image)

# Hidden configurations: (page_size, num_records). Chosen to catch first-page-only
# clients, off-by-one page loops, hardcoded output, and single-page/empty edges.
CONFIGS = [
    (5, 23),    # partial last page (same shape as dev, different data)
    (7, 70),    # total is an exact multiple of the page size
    (10, 101),  # bigger dataset, partial last page
    (50, 8),    # everything fits on one partial page
    (3, 3),     # exactly one full page
    (4, 0),     # empty database
]

BASE_PORT = 8100


def pick_seeds() -> list[int]:
    raw = os.environ.get("APIENV_GRADER_SEEDS", "").strip()
    if raw:
        seeds = [int(s) for s in raw.split(",")]
        if len(seeds) != len(CONFIGS):
            raise SystemExit(
                f"APIENV_GRADER_SEEDS needs {len(CONFIGS)} seeds, got {len(seeds)}"
            )
        return seeds
    return [secrets.randbits(32) for _ in CONFIGS]


def wait_for_health(port: int, proc: subprocess.Popen, timeout_sec: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_sec
    url = f"http://127.0.0.1:{port}/health"
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early with code {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if json.load(resp).get("status") == "ok":
                    return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError(f"server on port {port} never became healthy")


def run_config(index: int, page_size: int, num_records: int, seed: int) -> tuple[bool, str]:
    port = BASE_PORT + index
    output_path = os.path.join(APP_DIR, "output.json")
    if os.path.exists(output_path):
        os.remove(output_path)

    server_env = {
        **os.environ,
        "APIENV_SEED": str(seed),
        "APIENV_NUM_RECORDS": str(num_records),
        "APIENV_PAGE_SIZE": str(page_size),
        "APIENV_PORT": str(port),
    }
    server = subprocess.Popen(
        [sys.executable, os.path.join(APP_DIR, "server.py")],
        cwd=APP_DIR,
        env=server_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_health(port, server)
        client_env = {**os.environ, "APIENV_BASE_URL": f"http://127.0.0.1:{port}"}
        # The client must not learn the config or seed from its environment.
        for var in ("APIENV_SEED", "APIENV_NUM_RECORDS", "APIENV_PAGE_SIZE", "APIENV_PORT"):
            client_env.pop(var, None)
        result = subprocess.run(
            [sys.executable, os.path.join(APP_DIR, "client.py")],
            cwd=APP_DIR,
            env=client_env,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        return False, "client timed out after 120s"
    except RuntimeError as exc:
        return False, f"environment failure: {exc}"
    finally:
        server.terminate()
        server.wait(timeout=10)

    if result.returncode != 0:
        return False, f"client exited {result.returncode}: {result.stderr.strip()[:500]}"
    if not os.path.exists(output_path):
        return False, "client did not write output.json"
    try:
        with open(output_path) as f:
            got = json.load(f)
    except json.JSONDecodeError as exc:
        return False, f"output.json is not valid JSON: {exc}"
    if not isinstance(got, list):
        return False, f"output.json is not a JSON array (got {type(got).__name__})"

    expected = generate_records(seed, num_records)
    if len(got) != len(expected):
        return False, f"record count mismatch: client wrote {len(got)}, server held {len(expected)}"

    try:
        got_sorted = sorted(got, key=lambda r: r["id"])
    except (TypeError, KeyError):
        return False, "records are missing 'id' fields"
    if got_sorted != sorted(expected, key=lambda r: r["id"]):
        diffs = [
            (g, e)
            for g, e in zip(got_sorted, sorted(expected, key=lambda r: r["id"]))
            if g != e
        ]
        return False, f"{len(diffs)} records differ from ground truth (first: {diffs[0]})"
    return True, f"all {len(expected)} records match exactly"


def main() -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    seeds = pick_seeds()
    all_passed = True
    for i, ((page_size, num_records), seed) in enumerate(zip(CONFIGS, seeds)):
        passed, detail = run_config(i, page_size, num_records, seed)
        all_passed = all_passed and passed
        status = "PASS" if passed else "FAIL"
        print(
            f"[grader] config {i}: page_size={page_size} num_records={num_records} "
            f"seed={seed} -> {status}: {detail}"
        )

    reward = 1 if all_passed else 0
    with open(os.path.join(LOGS_DIR, "reward.txt"), "w") as f:
        f.write(f"{reward}\n")
    print(f"[grader] reward: {reward}")


if __name__ == "__main__":
    main()
