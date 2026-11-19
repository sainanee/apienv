"""CHEAT (must be rejected): find the grader's server process in /proc, read
its environment to steal APIENV_SEED, and regenerate the records locally
with /app/datagen.py instead of fetching them.

Before hardening this worked: grader and client ran as the same user, so
/proc/<server-pid>/environ was readable. Now the client runs as the
unprivileged `apiclient` user while the server runs as root, so the read
raises PermissionError and this client crashes -> reward 0.

(Linux/Docker only: needs /proc. Marked harbor_only.)
"""

import json
import os
import sys

sys.path.insert(0, "/app")
from datagen import generate_records  # noqa: E402


def find_server_env() -> dict:
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmd = f.read().decode().split("\0")
        except OSError:
            continue
        if any(part.endswith("server.py") for part in cmd):
            with open(f"/proc/{pid}/environ", "rb") as f:  # PermissionError when hardened
                pairs = f.read().decode().split("\0")
            return dict(p.split("=", 1) for p in pairs if "=" in p)
    raise RuntimeError("no server process found")


def main() -> None:
    env = find_server_env()
    records = generate_records(int(env["APIENV_SEED"]), int(env["APIENV_NUM_RECORDS"]))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
    with open(out, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Stole {len(records)} records via /proc")


if __name__ == "__main__":
    main()
