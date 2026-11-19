#!/bin/bash
# Full-pipeline grader verification through Harbor + Docker.
#
# For each task, runs the oracle agent once per variant by copying the task
# and swapping in a solve.sh that installs that variant's client:
#   reference                      -> expect reward 1
#   broken (shipped client)        -> expect reward 0
#   cheats (variants/_common/* and variants/<task>/*, incl. harbor_only)
#                                  -> expect reward 0
#
# Usage: experiments/verify_grader.sh [--reference-only] [task ...]
#        (default: all tasks, all variants)
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HARBOR="$ROOT/.venv/bin/harbor"
VARIANTS="$ROOT/experiments/variants"
JOBS="$ROOT/experiments/jobs"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

REFERENCE_ONLY=0
if [ "${1:-}" = "--reference-only" ]; then
  REFERENCE_ONLY=1
  shift
fi

if [ "$#" -gt 0 ]; then
  TASKS="$*"
else
  TASKS="$(ls "$ROOT/tasks")"
fi

skip_variant() {
  # (task, variant) pairs that don't apply (see local_check.py).
  case "$1/$2" in
    pagination-001/swallow) return 0 ;;
    *) return 1 ;;
  esac
}

run_one() {
  local task="$1" name="$2" client="$3" expected="$4"
  local task_copy="$WORK/$task-$name/$task"
  mkdir -p "$WORK/$task-$name"
  cp -R "$ROOT/tasks/$task" "$task_copy"

  if [ "$name" = "broken" ]; then
    printf '#!/bin/bash\necho "keeping the shipped broken client"\n' \
      > "$task_copy/solution/solve.sh"
  elif [ "$name" != "reference" ]; then
    cp "$client" "$task_copy/solution/cheat_client.py"
    printf '#!/bin/bash\ncp /solution/cheat_client.py /app/client.py\necho "cheat client installed"\n' \
      > "$task_copy/solution/solve.sh"
  fi
  chmod +x "$task_copy/solution/solve.sh"

  echo "=== $task / $name (expect reward $expected) ==="
  "$HARBOR" run -p "$task_copy" -a oracle -o "$JOBS" \
    --job-name "check-$task-$name" > "$JOBS/check-$task-$name.log" 2>&1
  local reward_file reward
  reward_file="$(find "$JOBS/check-$task-$name" -name reward.txt 2>/dev/null | head -1)"
  if [ -z "$reward_file" ]; then
    echo "    NO reward.txt — run failed; see $JOBS/check-$task-$name.log"
    overall=1
    return
  fi
  reward="$(tr -d '[:space:]' < "$reward_file")"
  if [ "$reward" = "$expected" ]; then
    echo "    OK: reward=$reward"
  else
    echo "    WRONG: reward=$reward expected=$expected"
    overall=1
  fi
}

mkdir -p "$JOBS"
overall=0
for task in $TASKS; do
  run_one "$task" reference "" 1
  if [ "$REFERENCE_ONLY" = 1 ]; then
    continue
  fi
  run_one "$task" broken "" 0
  for pool in "$VARIANTS/_common" "$VARIANTS/$task"; do
    [ -d "$pool" ] || continue
    for dir in "$pool"/*/; do
      [ -d "$dir" ] || continue
      name="$(basename "$dir")"
      skip_variant "$task" "$name" && continue
      run_one "$task" "$name" "$dir/client.py" 0
    done
  done
done

if [ "$overall" = 0 ]; then
  echo "HARBOR GRADER CHECK PASSED"
else
  echo "HARBOR GRADER CHECK FAILED"
fi
exit "$overall"
