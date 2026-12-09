#!/bin/bash
# Verifier entrypoint. The grader writes /logs/verifier/reward.txt itself;
# if it crashes before doing so, record a 0 so the trial still grades.
python3 /tests/run_grader.py || echo 0 > /logs/verifier/reward.txt
