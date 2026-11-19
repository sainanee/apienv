# Held-out evaluation set — FROZEN 19 Nov 2026

Frozen **before** any model-based tuning or training, per the plan. These
tasks are never used to tune prompts, difficulty, or (in Phase 3) for RL
training. They exist only to evaluate, before vs. after.

Near-duplicate variants are grouped by family so a whole family's held-out
member stays genuinely unseen.

## Held out (do not train or tune on these)

| Task | Family | Why this one |
|---|---|---|
| `pagination-003-offset` | pagination | subtlest pagination bug (server-capped limit) |
| `auth-002-token-refresh` | auth | the harder auth variant (mid-run expiry) |
| `retry-002-truncated` | transient failures | same skill as retry-001, different symptom |
| `combo-001-flaky-ratelimit` | combo | hardest task; tests composition of fixes |

## Training/dev pool

`pagination-001`, `pagination-002-cursor`, `auth-001-key-header`,
`retry-001-flaky`, `ratelimit-001-burst`, `timeout-001-slow`,
`malformed-001-legacy`

## Rules

- Grader/infrastructure fixes may touch held-out tasks (they share the common
  server and grader); task *content* changes there need a note here with the
  reason.
- Every held-out task was verified the same way as the pool (reference -> 1,
  broken/cheats -> 0) before freezing.
- If a held-out task turns out to be broken, fix it, re-verify, and note it
  here — don't quietly swap it for an easier one.
