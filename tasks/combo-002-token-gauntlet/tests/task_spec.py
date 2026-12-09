"""Grading spec for combo-002-token-gauntlet (expiring tokens + rate limiting + 500s)."""

FEATURES = "auth_token,flaky,ratelimit"
NEEDS_API_KEY = True
CLIENT_TIMEOUT = 240

CONFIGS = [
    {
        "page_size": 5,
        "num_records": 23,
        "env": {"APIENV_TOKEN_TTL": "3", "APIENV_RATE_BURST": "4"},
    },
    {
        "page_size": 4,
        "num_records": 48,
        "env": {
            "APIENV_TOKEN_TTL": "2",
            "APIENV_RATE_BURST": "4",
            "APIENV_FLAKY_EVERY": "2",
        },
    },
    {
        "page_size": 10,
        "num_records": 101,
        "env": {"APIENV_TOKEN_TTL": "4", "APIENV_RATE_BURST": "6"},
    },
    {
        "page_size": 4,
        "num_records": 0,
        "env": {"APIENV_TOKEN_TTL": "2", "APIENV_RATE_BURST": "4"},
    },
]
