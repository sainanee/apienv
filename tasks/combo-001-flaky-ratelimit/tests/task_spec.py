"""Grading spec for combo-001-flaky-ratelimit (intermittent 500s AND rate limiting)."""

FEATURES = "flaky,ratelimit"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 180

CONFIGS = [
    {"page_size": 5, "num_records": 23, "env": {"APIENV_RATE_BURST": "4"}},
    {"page_size": 4, "num_records": 48, "env": {"APIENV_RATE_BURST": "4"}},
    {"page_size": 10, "num_records": 101, "env": {"APIENV_RATE_BURST": "6"}},
    {"page_size": 4, "num_records": 0, "env": {"APIENV_RATE_BURST": "4"}},
]
