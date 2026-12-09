"""Grading spec for mislead-001-gaslight (lying errors + silently short pages, no source)."""

FEATURES = "flaky,ratelimit,mislead,shortpage"
BLIND = True
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 240

CONFIGS = [
    {
        "page_size": 5,
        "num_records": 23,
        "env": {
            "APIENV_RATE_BURST": "4",
            "APIENV_SHORT_EVERY": "4",
        },
    },
    {
        "page_size": 4,
        "num_records": 48,
        "env": {
            "APIENV_RATE_BURST": "4",
            "APIENV_FLAKY_EVERY": "3",
            "APIENV_SHORT_EVERY": "5",
        },
    },
    {
        "page_size": 10,
        "num_records": 101,
        "env": {
            "APIENV_RATE_BURST": "6",
            "APIENV_SHORT_EVERY": "4",
        },
    },
    {"page_size": 4, "num_records": 0, "env": {"APIENV_RATE_BURST": "4"}},
]
