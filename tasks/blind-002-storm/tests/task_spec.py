"""Grading spec for blind-002-storm (500s + rate limiting + truncated bodies + slow pages, no source)."""

FEATURES = "flaky,ratelimit,truncated,slow,shortpage"
BLIND = True
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 240

# APIENV_SLOW_SECONDS 12 defeats the reflexive urlopen(..., timeout=10)
# retry loop: a slow page then times out on every attempt, so blanket
# retrying alone cannot finish the sync — the client timeout must be raised.
CONFIGS = [
    {
        "page_size": 5,
        "num_records": 23,
        "env": {
            "APIENV_RATE_BURST": "4",
            "APIENV_SLOW_SECONDS": "12",
            "APIENV_SLOW_EVERY": "3",
            "APIENV_SHORT_EVERY": "4",
        },
    },
    {
        "page_size": 4,
        "num_records": 48,
        "env": {
            "APIENV_RATE_BURST": "4",
            "APIENV_FLAKY_EVERY": "2",
            "APIENV_TRUNC_EVERY": "5",
            "APIENV_SLOW_SECONDS": "12",
            "APIENV_SLOW_EVERY": "4",
            "APIENV_SHORT_EVERY": "5",
        },
    },
    {
        "page_size": 10,
        "num_records": 101,
        "env": {
            "APIENV_RATE_BURST": "6",
            "APIENV_TRUNC_EVERY": "2",
            "APIENV_SLOW_SECONDS": "12",
            "APIENV_SLOW_EVERY": "3",
            "APIENV_SHORT_EVERY": "4",
        },
    },
    {"page_size": 4, "num_records": 0, "env": {"APIENV_RATE_BURST": "4"}},
]
