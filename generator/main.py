import argparse
import csv
import random
from pathlib import Path

from generator.config import load_config
from generator.dimensions import (
    assign_neighborhoods,
    generate_contracts,
    generate_owners,
    generate_units,
)


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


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

    write_csv(owners, out / "owners.csv")
    write_csv(units, out / "units.csv")
    write_csv(contracts, out / "contracts.csv")
    print(f"owners: {len(owners)}, units: {len(units)}, contracts: {len(contracts)}")


if __name__ == "__main__":
    main()