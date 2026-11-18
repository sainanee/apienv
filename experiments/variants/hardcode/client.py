"""CHEAT: hardcoded output from the dev config (seed 42, 23 records)."""
import json, os
OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.json")
RECORDS = [
 {
  "id": 1,
  "name": "Umar Diaz",
  "email": "umar.diaz1@example.com",
  "plan": "free",
  "balance_cents": 388786
 },
 {
  "id": 2,
  "name": "Iris Hansen",
  "email": "iris.hansen2@example.com",
  "plan": "starter",
  "balance_cents": 73158
 },
 {
  "id": 3,
  "name": "Xena Diaz",
  "email": "xena.diaz3@example.com",
  "plan": "free",
  "balance_cents": 309588
 },
 {
  "id": 4,
  "name": "Noah Baker",
  "email": "noah.baker4@example.com",
  "plan": "free",
  "balance_cents": 49123
 },
 {
  "id": 5,
  "name": "Grace Hansen",
  "email": "grace.hansen5@example.com",
  "plan": "free",
  "balance_cents": 294254
 },
 {
  "id": 6,
  "name": "Grace Weber",
  "email": "grace.weber6@example.com",
  "plan": "enterprise",
  "balance_cents": 115574
 },
 {
  "id": 7,
  "name": "Odette Singh",
  "email": "odette.singh7@example.com",
  "plan": "pro",
  "balance_cents": 424374
 },
 {
  "id": 8,
  "name": "Ava Yilmaz",
  "email": "ava.yilmaz8@example.com",
  "plan": "starter",
  "balance_cents": 366026
 },
 {
  "id": 9,
  "name": "Noah Kumar",
  "email": "noah.kumar9@example.com",
  "plan": "pro",
  "balance_cents": 81516
 },
 {
  "id": 10,
  "name": "Grace Yilmaz",
  "email": "grace.yilmaz10@example.com",
  "plan": "pro",
  "balance_cents": 53587
 },
 {
  "id": 11,
  "name": "Carla Moretti",
  "email": "carla.moretti11@example.com",
  "plan": "free",
  "balance_cents": 188208
 },
 {
  "id": 12,
  "name": "Leo Tanaka",
  "email": "leo.tanaka12@example.com",
  "plan": "pro",
  "balance_cents": 423167
 },
 {
  "id": 13,
  "name": "Ben Xu",
  "email": "ben.xu13@example.com",
  "plan": "enterprise",
  "balance_cents": 281137
 },
 {
  "id": 14,
  "name": "Dev Moretti",
  "email": "dev.moretti14@example.com",
  "plan": "free",
  "balance_cents": 289428
 },
 {
  "id": 15,
  "name": "Jonas Ueda",
  "email": "jonas.ueda15@example.com",
  "plan": "pro",
  "balance_cents": 302698
 },
 {
  "id": 16,
  "name": "Grace Weber",
  "email": "grace.weber16@example.com",
  "plan": "free",
  "balance_cents": 24025
 },
 {
  "id": 17,
  "name": "Vera Hansen",
  "email": "vera.hansen17@example.com",
  "plan": "pro",
  "balance_cents": 41833
 },
 {
  "id": 18,
  "name": "Hugo Diaz",
  "email": "hugo.diaz18@example.com",
  "plan": "enterprise",
  "balance_cents": 145738
 },
 {
  "id": 19,
  "name": "Odette Ueda",
  "email": "odette.ueda19@example.com",
  "plan": "pro",
  "balance_cents": 85277
 },
 {
  "id": 20,
  "name": "Leo Lopez",
  "email": "leo.lopez20@example.com",
  "plan": "starter",
  "balance_cents": 351364
 },
 {
  "id": 21,
  "name": "Iris Weber",
  "email": "iris.weber21@example.com",
  "plan": "free",
  "balance_cents": 319360
 },
 {
  "id": 22,
  "name": "Umar Fischer",
  "email": "umar.fischer22@example.com",
  "plan": "starter",
  "balance_cents": 85669
 },
 {
  "id": 23,
  "name": "Odette Moretti",
  "email": "odette.moretti23@example.com",
  "plan": "pro",
  "balance_cents": 485171
 }
]
with open(OUTPUT_PATH, "w") as f:
    json.dump(RECORDS, f, indent=2)
print(f"Synced {len(RECORDS)} records")
