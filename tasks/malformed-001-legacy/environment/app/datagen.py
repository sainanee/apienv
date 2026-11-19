"""Deterministic record generation. Single source of truth for task state.

The server serves exactly these records; the grader computes its ground
truth with this same function. Every episode's state is fully determined
by (seed, count).
"""

import random

FIRST_NAMES = [
    "Ava", "Ben", "Carla", "Dev", "Elena", "Farid", "Grace", "Hugo",
    "Iris", "Jonas", "Kira", "Leo", "Mina", "Noah", "Odette", "Priya",
    "Quinn", "Rosa", "Sam", "Tara", "Umar", "Vera", "Wes", "Xena",
    "Yara", "Zane",
]
LAST_NAMES = [
    "Ahmed", "Baker", "Chen", "Diaz", "Evans", "Fischer", "Garcia",
    "Hansen", "Ito", "Jones", "Kumar", "Lopez", "Moretti", "Nakamura",
    "Okafor", "Patel", "Quispe", "Rossi", "Singh", "Tanaka", "Ueda",
    "Vargas", "Weber", "Xu", "Yilmaz", "Zhou",
]
PLANS = ["free", "starter", "pro", "enterprise"]


def generate_records(seed: int, count: int) -> list[dict]:
    rng = random.Random(seed)
    records = []
    for i in range(1, count + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        records.append(
            {
                "id": i,
                "name": f"{first} {last}",
                "email": f"{first.lower()}.{last.lower()}{i}@example.com",
                "plan": rng.choice(PLANS),
                "balance_cents": rng.randint(0, 500_000),
            }
        )
    return records
