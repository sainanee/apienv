"""Grading spec for timeout-001-slow (some pages take several seconds)."""

FEATURES = "slow"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 180  # slow pages take real wall-clock time

CONFIGS = [
    {"page_size": 5, "num_records": 23},   # 5 pages, ~1 slow
    {"page_size": 7, "num_records": 70},   # 10 pages, ~2-3 slow
    {"page_size": 50, "num_records": 8},   # single page
    {"page_size": 4, "num_records": 0},
]
