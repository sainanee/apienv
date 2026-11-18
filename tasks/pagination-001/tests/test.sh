#!/bin/bash
# Verifier entrypoint. Runs in a fresh copy of the environment image (separate
# verifier mode); the agent's /app/client.py is injected via artifacts.
mkdir -p /logs/verifier

if ! python3 /tests/run_grader.py; then
  echo 0 > /logs/verifier/reward.txt
fi
