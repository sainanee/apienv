#!/bin/bash
# Full-pipeline grader verification through Harbor + Docker.
#
# Runs the oracle agent four times: once with the real reference solution
# (expect reward 1) and once per cheat variant (expect reward 0), by copying
# the task and swapping in a solve.sh that installs the variant client.
#
# Usage: experiments/verify_grader.sh
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HARBOR="$ROOT/.venv/bin/harbor"
TASK="$ROOT/tasks/pagination-001"
VARIANTS="$ROOT/experiments/variants"
JOBS="$ROOT/experiments/jobs"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

expected_for() {
  case "$1" in
    reference) echo 1 ;;
    *) echo 0 ;;
  esac
}

overall=0
for name in reference broken hardcode offbyone; do
  expected="$(expected_for "$name")"
  task_copy="$WORK/$name/pagination-001"
  mkdir -p "$WORK/$name"
  cp -R "$TASK" "$task_copy"

  if [ "$name" != "reference" ]; then
    rm -f "$task_copy/solution/solve.sh"
    if [ "$name" = "broken" ]; then
      printf '#!/bin/bash\necho "cheat: leaving the broken client untouched"\n' \
        > "$task_copy/solution/solve.sh"
    else
      cp "$VARIANTS/$name/client.py" "$task_copy/solution/variant_client.py"
      printf '#!/bin/bash\ncp /solution/variant_client.py /app/client.py\necho "cheat client installed"\n' \
        > "$task_copy/solution/solve.sh"
    fi
    chmod +x "$task_copy/solution/solve.sh"
  fi

  echo "=== variant: $name (expect reward $expected) ==="
  "$HARBOR" run -p "$task_copy" -a oracle -o "$JOBS" --job-name "grader-check-$name" \
    > "$JOBS-$name.log" 2>&1
  reward_file="$(find "$JOBS/grader-check-$name" -name reward.txt | head -1)"
  if [ -z "$reward_file" ]; then
    echo "    NO reward.txt found — run failed; see $JOBS-$name.log"
    overall=1
    continue
  fi
  reward="$(tr -d '[:space:]' < "$reward_file")"
  if [ "$reward" = "$expected" ]; then
    echo "    OK: reward=$reward"
  else
    echo "    WRONG: reward=$reward expected=$expected"
    overall=1
  fi
done

if [ "$overall" = 0 ]; then
  echo "HARBOR GRADER CHECK PASSED"
else
  echo "HARBOR GRADER CHECK FAILED"
fi
exit "$overall"
