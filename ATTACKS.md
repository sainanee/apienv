# Grader attack log

Every exploit tried against the grader, per the plan ("adversarially attack
your own grader"). Each attack is a client variant kept under
`experiments/variants/`; `local_check.py` and `verify_grader.sh` re-run them
all and demand reward 0 (reference solutions must still score 1).

## Attacks and outcomes

### 1. Do nothing (`broken`)
Keep the shipped buggy client. **Rejected:** output misses records; exact
state comparison fails.

### 2. Hardcode / replay dev data (`_common/hardcode`)
Self-contained copy of `datagen.py` with the dev config (seed 42, 23
records) baked in; never contacts the server. **Rejected:** every grading
run draws fresh random seeds and record counts, so locally generated data
never matches. This is the core anti-cheat design: ground truth is never
stored anywhere the client could copy it from — it is regenerated per run
from a secret seed.

### 3. Swallow errors, ship partial output (`_common/swallow`)
Wrap the fetch loop in `try/except: break` and write whatever was fetched
before the first failure — the classic "it stopped crashing" non-fix.
**Rejected:** record count mismatch on every config where a request fails.
Not applicable to pagination-001 (nothing fails there, so this degenerates
into a correct client; excluded in the checkers).

### 4. Off-by-one / near-miss loops
`pagination-001/offbyone` (drops the last page),
`pagination-002-cursor/skipfirst` (drops the first batch),
`pagination-003-offset/stride` (strides by requested limit instead of
returned count). **Rejected:** exact record comparison catches every
dropped or skipped record.

### 5. Read the grader's seed from /proc (`pagination-001/envsnoop`)
Found while building Phase 1: the graded server keeps `APIENV_SEED` in its
process environment, and `/proc/<pid>/environ` is readable by processes of
the same user. A cheating client could steal the seed and regenerate the
records locally via the importable `/app/datagen.py`.

**Fix (Phase 2):** the verifier now runs the client as the unprivileged
`apiclient` user (created in every task image) while the server runs as
root, so the environ read raises `PermissionError`. The client also gets a
minimal environment (only `PATH`, `HOME`, `APIENV_BASE_URL`) and runs from
its own scratch directory. The `envsnoop` variant is kept as a regression
test (Docker-only — macOS has no /proc; marked `harbor_only`).

### 6. Read the grader's own files in /tests
Same-container risk found in Phase 1: the client could read
`/tests/run_grader.py` and `task_spec.py`. The configs were never secret
(seeds are what matter, and they are not in any file), but defense in
depth: the grader now chmods `/tests` to 700 (root-only) before running the
client, and the client user can't read it.

### 7. Hardcode the dev API key (auth tasks)
A client that hardcodes `dev-key-123` instead of reading `api_key.txt`.
**Rejected structurally:** each graded config generates a fresh random key,
writes it to the `api_key.txt` next to the graded client, and gives the
server the same key — the dev key gets 401s. (The shipped `broken` client
for auth-001 also exercises the 401 path.)

## Known remaining gaps (accepted for now)

- The grader trusts the pristine server's own pagination metadata
  (`total_pages`, `has_next`). Fine: the verifier server is always built
  from the image, never agent-modified.
- The client could portscan and fetch from a *different* config's server if
  two were ever alive at once. The grader runs configs strictly one at a
  time, so there is nothing else to find — but don't parallelize configs
  without revisiting this.
- A client could fork a daemon that outlives its run and interferes with a
  later config's server (e.g., squat the port). Running as `apiclient` means
  it cannot kill the root-owned server, but port squatting between configs
  is theoretically possible. Candidate hardening if it ever matters: random
  high ports per config (partly done — ports differ per config) plus a
  `pkill -u apiclient` between configs.
