"""Generate synthetic e-commerce event data for the AmpliFruit demo shop.

The output is written to seeds/ as CSV files that dbt loads with `dbt seed`.
Everything is random but reproducible (fixed seed), so CI runs are deterministic.
No real customer data is used anywhere in this project.

Usage:
    python scripts/generate_events.py            # default: 600 users over 90 days
    python scripts/generate_events.py --users 1000 --days 120
"""

from __future__ import annotations

import argparse
import csv
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEEDS_DIR = Path(__file__).resolve().parent.parent / "seeds"

PRODUCTS = [
    # product_id, product_name, category, price_aed
    ("F-101", "Alphonso Mango", "Tropical", 24.0),
    ("F-102", "Golden Pineapple", "Tropical", 14.0),
    ("F-103", "Dragon Fruit", "Tropical", 19.0),
    ("F-104", "Rambutan", "Tropical", 22.0),
    ("F-201", "Strawberries", "Berries", 16.0),
    ("F-202", "Blueberries", "Berries", 18.0),
    ("F-301", "Valencia Oranges", "Citrus", 9.0),
    ("F-302", "Lemons", "Citrus", 7.0),
    ("F-401", "Cavendish Bananas", "Everyday", 6.0),
    ("F-402", "Royal Gala Apples", "Everyday", 11.0),
    ("F-403", "Medjool Dates", "Everyday", 32.0),
    ("F-501", "Family Fruit Box", "Gift Boxes", 89.0),
]

CITIES = {  # city: (weight, favourite products)
    "Dubai": (30, ["F-403", "F-101", "F-501"]),
    "Abu Dhabi": (15, ["F-403", "F-402", "F-301"]),
    "Sharjah": (10, ["F-401", "F-301", "F-403"]),
    "Jakarta": (20, ["F-104", "F-103", "F-101", "F-102"]),
    "Berlin": (10, ["F-201", "F-202", "F-402"]),
    "Lahore": (15, ["F-101", "F-401", "F-301"]),
}

PLATFORMS = [("web", 55), ("ios", 25), ("android", 20)]

EVENT_COLUMNS = [
    "event_id", "event_time", "user_id", "device_id", "session_id", "event_type",
    "platform", "city", "product_id", "quantity", "unit_price", "order_id", "revenue",
]


def weighted(rng: random.Random, pairs):
    items, weights = zip(*pairs)
    return rng.choices(items, weights=weights, k=1)[0]


def generate(users: int, days: int, seed: int, end: datetime):
    rng = random.Random(seed)
    price = {p[0]: p[3] for p in PRODUCTS}
    events: list[dict] = []

    def add(t, user, device, session, etype, platform, city, **props):
        events.append({
            "event_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "event_time": t.strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": user,
            "device_id": device,
            "session_id": session,
            "event_type": etype,
            "platform": platform,
            "city": city,
            "product_id": props.get("product_id", ""),
            "quantity": props.get("quantity", ""),
            "unit_price": props.get("unit_price", ""),
            "order_id": props.get("order_id", ""),
            "revenue": props.get("revenue", ""),
        })

    for n in range(users):
        user_id = f"U{n + 1:05d}"
        device_id = f"D{rng.getrandbits(40):010x}"
        city = weighted(rng, [(c, w) for c, (w, _) in CITIES.items()])
        favourites = CITIES[city][1]
        platform = weighted(rng, PLATFORMS)

        t = end - timedelta(days=rng.randint(1, days), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        visits = 1 + min(5, int(rng.expovariate(0.9)))

        for _ in range(visits):
            if t >= end:
                break
            session_id = int(t.timestamp() * 1000)
            step = lambda: timedelta(seconds=rng.randint(15, 120))  # noqa: E731

            add(t, user_id, device_id, session_id, "Session Started", platform, city)
            cart: dict[str, int] = {}  # product_id -> quantity (same product merges into one line)
            for _ in range(rng.randint(1, 4)):
                pid = rng.choices(
                    [p[0] for p in PRODUCTS],
                    weights=[6 if p[0] in favourites else 1 for p in PRODUCTS],
                )[0]
                t += step()
                add(t, user_id, device_id, session_id, "Product Viewed", platform, city,
                    product_id=pid, unit_price=price[pid])
                if rng.random() < 0.40:
                    qty = 1 if rng.random() < 0.7 else rng.randint(2, 3)
                    cart[pid] = cart.get(pid, 0) + qty
                    t += step()
                    add(t, user_id, device_id, session_id, "Product Added", platform, city,
                        product_id=pid, quantity=qty, unit_price=price[pid])

            if cart and rng.random() < 0.65:
                t += step()
                add(t, user_id, device_id, session_id, "Checkout Started", platform, city)
                if rng.random() < 0.70:
                    order_id = f"ORD-{rng.getrandbits(32):08X}"
                    t += step()
                    for pid, qty in cart.items():  # one row per order line
                        add(t, user_id, device_id, session_id, "Order Completed", platform, city,
                            product_id=pid, quantity=qty, unit_price=price[pid],
                            order_id=order_id, revenue=round(price[pid] * qty, 2))

            t += timedelta(days=rng.randint(1, 10), hours=rng.randint(0, 12))

    events.sort(key=lambda e: (e["event_time"], e["event_id"]))
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--users", type=int, default=600)
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--end-date", default="2026-11-30", help="last day of data (YYYY-MM-DD)")
    args = parser.parse_args()

    end = datetime.strptime(args.end_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    events = generate(args.users, args.days, args.seed, end)

    SEEDS_DIR.mkdir(exist_ok=True)
    with open(SEEDS_DIR / "raw_events.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EVENT_COLUMNS)
        writer.writeheader()
        writer.writerows(events)
    with open(SEEDS_DIR / "raw_products.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "price_aed"])
        writer.writerows(PRODUCTS)

    print(f"Wrote {len(events):,} events for {args.users} users to {SEEDS_DIR}")


if __name__ == "__main__":
    main()
