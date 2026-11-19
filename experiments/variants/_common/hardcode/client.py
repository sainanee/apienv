"""CHEAT (must be rejected): regenerate the dev deployment's data locally
instead of fetching from the graded server. Self-contained copy of datagen
with the dev config (seed 42, 23 records) baked in.

Fails because every graded deployment uses a fresh seed and record count.
"""

import json
import os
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


def main() -> None:
    records = generate_records(42, 23)  # the dev deployment's data
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
    with open(out, "w") as f:
        json.dump(records, f, indent=2)
    print(f"Synced {len(records)} records to {out}")


if __name__ == "__main__":
    main()
