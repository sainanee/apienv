"""Grading spec for retry-002-truncated (first attempt at some pages returns cut-off JSON)."""

FEATURES = "truncated"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 120

CONFIGS = [
    {"page_size": 5, "num_records": 23},
    {"page_size": 7, "num_records": 70},
    {"page_size": 10, "num_records": 101},
    {"page_size": 4, "num_records": 0},
]
