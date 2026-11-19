"""Grading spec for pagination-003-offset (offset/limit with a server-capped limit)."""

FEATURES = "offset"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 120

CONFIGS = [
    {"page_size": 5, "num_records": 23},
    {"page_size": 7, "num_records": 70},
    {"page_size": 10, "num_records": 101},
    {"page_size": 50, "num_records": 8},
    {"page_size": 3, "num_records": 3},
    {"page_size": 4, "num_records": 0},
]
