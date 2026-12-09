#!/usr/bin/env python3
"""Summarize a Harbor baseline job: per-task success rate vs the RL window.

Usage: python experiments/baseline/summarize.py runs/<job-name> [more-jobs...]

Walks every trial directory (any subdir holding a result.json with a
task_name), groups by task, and reports success rate (reward == 1.0),
errors, cost, and whether the task lands in the 20-70% window GRPO needs.
"""

import json
import sys
from pathlib import Path

WINDOW_LO, WINDOW_HI = 0.20, 0.70


def collect(job_dirs):
    tasks = {}
    for job in job_dirs:
        for rj in sorted(Path(job).glob("*/result.json")):
            d = json.loads(rj.read_text())
            name = d.get("task_name")
            if not name:
                continue
            name = name.split("/")[-1]
            t = tasks.setdefault(
                name, {"n": 0, "wins": 0, "errors": 0, "cost": 0.0}
            )
            t["n"] += 1
            vr = d.get("verifier_result") or {}
            reward = (vr.get("rewards") or {}).get("reward")
            if reward == 1.0:
                t["wins"] += 1
            if d.get("exception_info"):
                t["errors"] += 1
            ar = d.get("agent_result") or {}
            t["cost"] += ar.get("cost_usd") or 0.0
    return tasks


def verdict(rate):
    if rate < WINDOW_LO:
        return "too hard"
    if rate > WINDOW_HI:
        return "too easy"
    return "IN WINDOW"


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    tasks = collect(argv[1:])
    if not tasks:
        sys.exit(f"no trial result.json found under {argv[1:]}")

    w = max(len(t) for t in tasks)
    print(f"{'task':<{w}}  {'n':>3} {'wins':>4} {'rate':>6} {'errs':>4} "
          f"{'cost':>7}  verdict (window {WINDOW_LO:.0%}-{WINDOW_HI:.0%})")
    tot_n = tot_w = tot_e = 0
    tot_c = 0.0
    for name in sorted(tasks):
        t = tasks[name]
        rate = t["wins"] / t["n"]
        print(f"{name:<{w}}  {t['n']:>3} {t['wins']:>4} {rate:>6.0%} "
              f"{t['errors']:>4} ${t['cost']:>6.2f}  {verdict(rate)}")
        tot_n += t["n"]; tot_w += t["wins"]; tot_e += t["errors"]
        tot_c += t["cost"]
    print(f"{'TOTAL':<{w}}  {tot_n:>3} {tot_w:>4} {tot_w / tot_n:>6.0%} "
          f"{tot_e:>4} ${tot_c:>6.2f}")
    in_window = sum(
        1 for t in tasks.values()
        if WINDOW_LO <= t["wins"] / t["n"] <= WINDOW_HI
    )
    print(f"\n{in_window}/{len(tasks)} tasks in the RL window.")


if __name__ == "__main__":
    main(sys.argv)
