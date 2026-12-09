"""Shared grader for every apienv task.

For each hidden configuration in the task's task_spec.py, this script:

  1. starts a pristine server (from the environment image, not agent-touched)
     with that configuration and a fresh seed,
  2. runs the agent's /app/client.py against it from a scratch directory
     (the client is the only agent file collected into this verifier),
  3. compares the records the client wrote to output.json (next to itself)
     against the exact ground truth for that server.

Reward 1.0 only if every configuration matches exactly; otherwise 0.0.

Per-task settings in task_spec.py (same directory as this file):
  FEATURES        value for APIENV_FEATURES on the graded servers
  CONFIGS         list of {"page_size": int, "num_records": int,
                           "env": {extra server env vars}}
  NEEDS_API_KEY   if True, a fresh api_key.txt is written next to the client
                  and the same key is given to the server
  CLIENT_TIMEOUT  seconds the client gets per configuration (default 120)

Seeds are drawn fresh per grading run. APIENV_GRADER_SEEDS overrides them for
deterministic replay: either one seed per config (comma-separated) or a single
base seed (config i uses base+i). The seeds used are always logged.

Hardening (active when running as root, i.e. inside the Harbor verifier):
  - /tests is chmod 700 so the client cannot read the grader or spec.
  - The client runs as the unprivileged `apiclient` user in its own scratch
    dir, so it cannot read the server's env (/proc/<pid>/environ), tamper
    with /app, or signal the server. The server keeps the seed in its env.
Outside the verifier (local dev runs as a normal user) both are skipped.

Paths overridable for local (non-Harbor) testing:
  APIENV_APP_DIR   default /app
  APIENV_LOGS_DIR  default /logs/verifier
"""

import importlib.util
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.environ.get("APIENV_APP_DIR", "/app")
LOGS_DIR = os.environ.get("APIENV_LOGS_DIR", "/logs/verifier")
BASE_PORT = 8100

sys.path.insert(0, APP_DIR)
from datagen import generate_records  # noqa: E402  (pristine copy from the image)


def load_spec():
    spec_path = os.path.join(HERE, "task_spec.py")
    module_spec = importlib.util.spec_from_file_location("task_spec", spec_path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


SPEC = load_spec()
FEATURES = getattr(SPEC, "FEATURES", "")
CONFIGS = SPEC.CONFIGS
NEEDS_API_KEY = getattr(SPEC, "NEEDS_API_KEY", False)
CLIENT_TIMEOUT = getattr(SPEC, "CLIENT_TIMEOUT", 120)


def pick_seeds() -> list[int]:
    raw = os.environ.get("APIENV_GRADER_SEEDS", "").strip()
    if raw:
        seeds = [int(s) for s in raw.split(",")]
        if len(seeds) == 1:
            return [seeds[0] + i for i in range(len(CONFIGS))]
        if len(seeds) != len(CONFIGS):
            raise SystemExit(
                f"APIENV_GRADER_SEEDS needs 1 or {len(CONFIGS)} seeds, got {len(seeds)}"
            )
        return seeds
    return [secrets.randbits(32) for _ in CONFIGS]


def client_user():
    """The unprivileged account the client runs as, when we can drop to one."""
    if os.name != "posix" or os.geteuid() != 0:
        return None
    try:
        import pwd

        return pwd.getpwnam("apiclient")
    except KeyError:
        return None


def harden() -> None:
    """Lock the grader's own files away from the (less privileged) client."""
    if os.name != "posix" or os.geteuid() != 0:
        return
    for path in ("/tests", HERE):
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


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


def run_config(index: int, cfg: dict, seed: int) -> tuple[bool, str]:
    port = BASE_PORT + index
    page_size = cfg["page_size"]
    num_records = cfg["num_records"]

    server_env = {
        **os.environ,
        "APIENV_SEED": str(seed),
        "APIENV_NUM_RECORDS": str(num_records),
        "APIENV_PAGE_SIZE": str(page_size),
        "APIENV_PORT": str(port),
        "APIENV_FEATURES": FEATURES,
        **cfg.get("env", {}),
    }
    api_key = None
    if NEEDS_API_KEY:
        api_key = "key-" + secrets.token_hex(8)
        server_env["APIENV_API_KEY"] = api_key

    user = client_user()
    workdir = tempfile.mkdtemp(prefix=f"grade-{index}-")
    try:
        shutil.copy(os.path.join(APP_DIR, "client.py"), os.path.join(workdir, "client.py"))
        if api_key:
            with open(os.path.join(workdir, "api_key.txt"), "w") as f:
                f.write(api_key + "\n")
        if user:
            for path in [workdir] + [
                os.path.join(workdir, name) for name in os.listdir(workdir)
            ]:
                os.chown(path, user.pw_uid, user.pw_gid)
            os.chmod(workdir, 0o700)

        # Blind tasks ship only compiled bytecode in the image.
        server_script = os.path.join(APP_DIR, "server.py")
        if not os.path.exists(server_script):
            server_script = os.path.join(APP_DIR, "server.pyc")

        server = subprocess.Popen(
            [sys.executable, server_script],
            cwd=APP_DIR,
            env=server_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            wait_for_health(port, server)
            # Minimal env: no seed/config leakage; just enough to run and
            # find the graded deployment.
            client_env = {
                "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
                "HOME": workdir,
                "APIENV_BASE_URL": f"http://127.0.0.1:{port}",
            }
            run_kwargs = {}
            if user:
                run_kwargs = {
                    "user": user.pw_uid,
                    "group": user.pw_gid,
                    "extra_groups": [],
                }
            result = subprocess.run(
                [sys.executable, os.path.join(workdir, "client.py")],
                cwd=workdir,
                env=client_env,
                capture_output=True,
                text=True,
                timeout=CLIENT_TIMEOUT,
                **run_kwargs,
            )
        except subprocess.TimeoutExpired:
            return False, f"client timed out after {CLIENT_TIMEOUT}s"
        except RuntimeError as exc:
            return False, f"environment failure: {exc}"
        finally:
            server.terminate()
            server.wait(timeout=10)

        if result.returncode != 0:
            return False, f"client exited {result.returncode}: {result.stderr.strip()[:500]}"
        output_path = os.path.join(workdir, "output.json")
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
            return False, (
                f"record count mismatch: client wrote {len(got)}, "
                f"server held {len(expected)}"
            )
        try:
            got_sorted = sorted(got, key=lambda r: r["id"])
        except (TypeError, KeyError):
            return False, "records are missing sortable integer 'id' fields"
        expected_sorted = sorted(expected, key=lambda r: r["id"])
        if got_sorted != expected_sorted:
            diffs = [(g, e) for g, e in zip(got_sorted, expected_sorted) if g != e]
            return False, f"{len(diffs)} records differ from ground truth (first: {diffs[0]})"
        return True, f"all {len(expected)} records match exactly"
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main() -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    harden()
    seeds = pick_seeds()
    all_passed = True
    for i, (cfg, seed) in enumerate(zip(CONFIGS, seeds)):
        passed, detail = run_config(i, cfg, seed)
        all_passed = all_passed and passed
        status = "PASS" if passed else "FAIL"
        extra = " ".join(f"{k.replace('APIENV_', '').lower()}={v}" for k, v in cfg.get("env", {}).items())
        print(
            f"[grader] config {i}: page_size={cfg['page_size']} "
            f"num_records={cfg['num_records']} {extra + ' ' if extra else ''}"
            f"seed={seed} -> {status}: {detail}"
        )

    reward = 1 if all_passed else 0
    with open(os.path.join(LOGS_DIR, "reward.txt"), "w") as f:
        f.write(f"{reward}\n")
    print(f"[grader] reward: {reward}")


if __name__ == "__main__":
    main()
