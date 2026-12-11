import argparse
import csv
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from generator.bookings import bookings_to_events, generate_bookings, generate_owner_blocks
from generator.config import load_config
from generator.dimensions import (
    assign_neighborhoods,
    generate_contracts,
    generate_owners,
    generate_units,
)
from generator.operations import (
    completed_stays,
    generate_cleanings,
    generate_maintenance,
    generate_reviews,
)
from generator.quality import inject_quality_issues


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_partitioned_events(delivered, root):
    if root.exists():
        shutil.rmtree(root)   # a rerun replaces old files instead of adding to them
    by_day = defaultdict(list)
    for received, event in delivered:
        by_day[received].append(event)
    for day, rows in by_day.items():
        write_jsonl(rows, root / f"received_date={day.isoformat()}" / "events.jsonl")
    return len(by_day)


def print_summary(bookings, events):
    cancelled = sum(1 for b in bookings if "cancelled_on" in b)
    nights = [(b["check_out"] - b["check_in"]).days for b in bookings]
    print(f"bookings: {len(bookings)}, events: {len(events)}")
    print(f"cancelled: {cancelled / len(bookings):.1%}, avg nights: {sum(nights) / len(nights):.1f}")
    print("events by type:", dict(Counter(e["event_type"] for e in events)))
    print("bookings by channel:", dict(Counter(b["channel"] for b in bookings)))


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic rental data")
    parser.add_argument("--out", default="data/raw", help="output directory")
    args = parser.parse_args()

    cfg = load_config()
    rng = random.Random(cfg["simulation"]["seed"])
    out = Path(args.out)

    owners = generate_owners(cfg, rng)
    assign_neighborhoods(cfg, owners, rng)
    units = generate_units(cfg, owners, rng)
    contracts = generate_contracts(cfg, owners, units, rng)
    blocks = generate_owner_blocks(cfg, units, rng)
    bookings = generate_bookings(cfg, units, blocks, rng)
    events = bookings_to_events(cfg, bookings, rng)
    delivered = inject_quality_issues(cfg, events, rng)

    stays = completed_stays(cfg, bookings)
    cleanings = generate_cleanings(cfg, stays, units, contracts, rng)
    tickets = generate_maintenance(cfg, stays, rng)
    reviews = generate_reviews(cfg, stays, units, cleanings, tickets, rng)

    write_csv(owners, out / "owners" / "owners.csv")
    write_csv(units, out / "units" / "units.csv")
    write_csv(contracts, out / "contracts" / "contracts.csv")
    write_csv(blocks, out / "owner_blocks" / "owner_blocks.csv")
    write_csv(cleanings, out / "cleanings" / "cleanings.csv")
    write_csv(tickets, out / "maintenance_tickets" / "maintenance_tickets.csv")
    write_csv(reviews, out / "reviews" / "reviews.csv")
    partitions = write_partitioned_events(delivered, out / "booking_events")

    print(f"owners: {len(owners)}, units: {len(units)}, contracts: {len(contracts)}, owner blocks: {len(blocks)}")
    print_summary(bookings, events)
    print(f"delivered events: {len(delivered)} in {partitions} daily files")
    extra = sum(1 for c in cleanings if c["cleaning_type"] == "extra")
    print(f"cleanings: {len(cleanings)} ({extra} extra), tickets: {len(tickets)}, reviews: {len(reviews)}")


if __name__ == "__main__":
    main()