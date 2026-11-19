"""Grading spec for malformed-001-legacy (some pages return legacy-v1 field names)."""

FEATURES = "legacy"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 120

CONFIGS = [
    {"page_size": 5, "num_records": 23},
    {"page_size": 7, "num_records": 70},
    {"page_size": 10, "num_records": 101},
    {"page_size": 3, "num_records": 3},
    {"page_size": 4, "num_records": 0},
]
