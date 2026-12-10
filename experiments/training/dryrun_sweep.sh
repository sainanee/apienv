#!/usr/bin/env bash
# Overnight harness dry run (no GPU): measure pool success rates under the two
# candidate training harnesses, using OpenRouter's Qwen3.5-9B as the policy.
#   terminus-2     host-side (baseline harness)      --expose direct (no tunnel)
#   mini-swe-agent in-sandbox (TRL example default)  --expose gradio (sandbox must
#                                                     reach the capture proxy; on
#                                                     Mac Docker direct can't)
# K rollouts per task per harness, sequential. Failures don't stop the sweep.
# Results: dryrun/results/<harness>/k<k>-t<i>.json ; summary at the end.
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
K="${K:-8}"
export OPENENV_LLM_API_KEY="${OPENENV_LLM_API_KEY:-$(sed -n 's/^OPENROUTER_API_KEY=//p' ../../.env)}"
[ -n "$OPENENV_LLM_API_KEY" ] || { echo "no API key"; exit 1; }

run_sweep() {
  local harness="$1" expose="$2"
  mkdir -p "dryrun/results/$harness"
  for k in $(seq 1 "$K"); do
    for i in 0 1 2; do
      local out="dryrun/results/$harness/k$k-t$i.json"
      [ -s "$out" ] && continue  # resumable
      echo "=== $harness k$k task$i $(date +%H:%M:%S) ==="
      .venv-dryrun/bin/openenv harbor rollout \
        --llm-url https://openrouter.ai/api/v1 \
        --model qwen/qwen3.5-9b \
        --dataset ./pool --task-index "$i" \
        --harness "$harness" --sandbox docker --expose "$expose" \
        --trials-dir dryrun/trials --out "$out" || true
    done
  done
}

run_sweep terminus-2 direct
run_sweep mini-swe-agent gradio

python3 - <<'EOF'
import json, glob, collections
rates = collections.defaultdict(lambda: collections.defaultdict(list))
for f in sorted(glob.glob("dryrun/results/*/k*-t*.json")):
    harness = f.split("/")[2]
    try:
        r = json.load(open(f))[0]
    except Exception:
        continue
    rates[harness][r["task_name"]].append((r.get("reward") or 0.0, r.get("ok"), r.get("n_turns", 0)))
lines = ["# Dry-run sweep: pool success under training harnesses\n"]
for h, tasks in rates.items():
    lines.append(f"\n## {h}\n")
    for t, rs in sorted(tasks.items()):
        solved = sum(1 for rw, _, _ in rs if rw >= 1.0)
        errs = sum(1 for _, ok, _ in rs if not ok)
        turns = [n for _, _, n in rs if n]
        avg = sum(turns) / len(turns) if turns else 0
        lines.append(f"- {t}: {solved}/{len(rs)} solved ({100*solved/len(rs):.0f}%), {errs} errored, avg {avg:.0f} turns")
out = "\n".join(lines) + "\n"
open("dryrun/SUMMARY.md", "w").write(out)
print(out)
EOF
echo "SWEEP DONE $(date)"
