"""Grading spec for auth-002-token-refresh (short-lived bearer tokens)."""

FEATURES = "auth_token"
NEEDS_API_KEY = True
CLIENT_TIMEOUT = 120

# TTL = how many /records requests one token survives. Most configs need more
# pages than that, so a client that never refreshes dies mid-run.
CONFIGS = [
    {"page_size": 5, "num_records": 23, "env": {"APIENV_TOKEN_TTL": "3"}},   # 5 pages
    {"page_size": 7, "num_records": 70, "env": {"APIENV_TOKEN_TTL": "4"}},   # 10 pages
    {"page_size": 10, "num_records": 101, "env": {"APIENV_TOKEN_TTL": "2"}}, # 11 pages
    {"page_size": 3, "num_records": 3, "env": {"APIENV_TOKEN_TTL": "5"}},    # 1 page: no expiry
    {"page_size": 4, "num_records": 0, "env": {"APIENV_TOKEN_TTL": "3"}},
]
