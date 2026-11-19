"""Grading spec for auth-001-key-header (API key sent in the wrong header)."""

FEATURES = "auth_key"
NEEDS_API_KEY = True  # fresh key per config, written next to the graded client
CLIENT_TIMEOUT = 120

CONFIGS = [
    {"page_size": 5, "num_records": 23},
    {"page_size": 7, "num_records": 70},
    {"page_size": 50, "num_records": 8},
    {"page_size": 4, "num_records": 0},
]
