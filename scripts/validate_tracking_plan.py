"""Validate the tracking plan and the raw event data against it.

Checks:
  1. Event names follow the convention: Title Case words (e.g. "Product Viewed").
  2. Property names follow the convention: snake_case (e.g. "unit_price").
  3. Every event type in seeds/raw_events.csv is defined in the tracking plan.
  4. Every column in the raw data is a documented property.
  5. Required properties are filled in for every event of that type.

Exits with code 1 if any check fails, which fails the CI pipeline.
"""

from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PLAN_FILE = ROOT / "tracking_plan" / "tracking_plan.yml"
EVENTS_FILE = ROOT / "seeds" / "raw_events.csv"

EVENT_NAME = re.compile(r"^[A-Z][a-z0-9]*( [A-Z][a-z0-9]*)+$")
PROPERTY_NAME = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")


def main() -> int:
    plan = yaml.safe_load(PLAN_FILE.read_text(encoding="utf-8"))
    events = {e["name"]: e for e in plan["events"]}
    properties = {p["name"] for p in plan["properties"]}
    errors: list[str] = []

    for name in events:
        if not EVENT_NAME.match(name):
            errors.append(f"Event name '{name}' is not Title Case (e.g. 'Product Viewed').")
    for name in properties:
        if not PROPERTY_NAME.match(name):
            errors.append(f"Property name '{name}' is not snake_case (e.g. 'unit_price').")
    for e in events.values():
        for p in e.get("required_properties", []):
            if p not in properties:
                errors.append(f"Event '{e['name']}' requires undocumented property '{p}'.")

    with open(EVENTS_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = list(reader)

    for col in columns:
        if col not in properties:
            errors.append(f"Column '{col}' in raw data is not documented in the tracking plan.")

    seen = Counter(r["event_type"] for r in rows)
    for etype in seen:
        if etype not in events:
            errors.append(f"Event '{etype}' appears in the data ({seen[etype]} rows) but is not in the tracking plan.")

    missing = Counter()
    for r in rows:
        spec = events.get(r["event_type"])
        if not spec:
            continue
        for p in spec.get("required_properties", []):
            if r.get(p, "") == "":
                missing[(r["event_type"], p)] += 1
    for (etype, p), n in missing.items():
        errors.append(f"Event '{etype}' is missing required property '{p}' in {n} rows.")

    print(f"Tracking plan: {len(events)} events, {len(properties)} properties")
    print(f"Raw data: {len(rows):,} rows, {len(seen)} event types")
    for etype, n in sorted(seen.items()):
        print(f"  {etype:<20} {n:>7,}")

    if errors:
        print(f"\nFAILED: {len(errors)} problem(s) found")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("\nPASSED: data matches the tracking plan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
