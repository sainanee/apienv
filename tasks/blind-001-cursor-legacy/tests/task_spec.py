"""Grading spec for blind-001-cursor-legacy (opaque cursors + legacy records, no server source)."""

FEATURES = "cursor,legacy"
BLIND = True
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 120

CONFIGS = [
    {"page_size": 5, "num_records": 23, "env": {}},
    {"page_size": 4, "num_records": 57, "env": {"APIENV_LEGACY_EVERY": "3"}},
    {"page_size": 10, "num_records": 101, "env": {"APIENV_LEGACY_EVERY": "2"}},
    {"page_size": 5, "num_records": 0, "env": {}},
]
