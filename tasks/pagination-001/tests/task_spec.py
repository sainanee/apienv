"""Grading spec for pagination-001 (page-number pagination, first-page-only bug)."""

FEATURES = ""
NEEDS_API_KEY = False
CLIENT_TIMEOUT = 120

# Chosen to catch first-page-only clients, off-by-one page loops, hardcoded
# output, and single-page/empty edges.
CONFIGS = [
    {"page_size": 5, "num_records": 23},    # partial last page (dev shape, new data)
    {"page_size": 7, "num_records": 70},    # exact multiple of the page size
    {"page_size": 10, "num_records": 101},  # bigger dataset, partial last page
    {"page_size": 50, "num_records": 8},    # everything fits on one partial page
    {"page_size": 3, "num_records": 3},     # exactly one full page
    {"page_size": 4, "num_records": 0},     # empty database
]
