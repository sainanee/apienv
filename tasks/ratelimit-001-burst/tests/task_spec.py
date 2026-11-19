"""Grading spec for ratelimit-001-burst (429 + Retry-After after a small burst)."""

FEATURES = "ratelimit"
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 180  # honoring Retry-After takes wall-clock time

CONFIGS = [
    {"page_size": 5, "num_records": 23, "env": {"APIENV_RATE_BURST": "4"}},   # 5 pages
    {"page_size": 4, "num_records": 48, "env": {"APIENV_RATE_BURST": "4"}},   # 12 pages
    {"page_size": 10, "num_records": 101, "env": {"APIENV_RATE_BURST": "6"}}, # 11 pages
    {"page_size": 4, "num_records": 0, "env": {"APIENV_RATE_BURST": "4"}},
]
