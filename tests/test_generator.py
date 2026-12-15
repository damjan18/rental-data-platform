import random
from collections import defaultdict
from datetime import timedelta

import pytest

from generator.bookings import bookings_to_events, generate_bookings, generate_owner_blocks
from generator.config import load_config, validate
from generator.dimensions import (
    assign_neighborhoods,
    generate_contracts,
    generate_owners,
    generate_units,
)


def build(cfg):
    rng = random.Random(cfg["simulation"]["seed"])
    owners = generate_owners(cfg, rng)
    assign_neighborhoods(cfg, owners, rng)
    units = generate_units(cfg, owners, rng)
    contracts = generate_contracts(cfg, owners, units, rng)
    blocks = generate_owner_blocks(cfg, units, rng)
    bookings = generate_bookings(cfg, units, blocks, rng)
    events = bookings_to_events(cfg, bookings, rng)
    return owners, units, contracts, blocks, bookings, events


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def data(cfg):
    return build(cfg)


def test_config_rejects_shares_that_do_not_sum_to_one(cfg):
    broken = {**cfg, "channels": {**cfg["channels"], "direct": {"commission_pct": 0, "share": 0.5}}}
    with pytest.raises(ValueError):
        validate(broken)


def test_generator_is_deterministic(cfg, data):
    assert build(cfg)[5] == data[5]


def test_unit_count_matches_config(cfg, data):
    _, units, *_ = data
    assert len(units) == sum(n["units"] for n in cfg["neighborhoods"].values())


def test_owner_units_stay_in_one_neighborhood(data):
    _, units, *_ = data
    neighborhoods = defaultdict(set)
    for unit in units:
        neighborhoods[unit["owner_id"]].add(unit["neighborhood"])
    assert all(len(n) == 1 for n in neighborhoods.values())


def test_contract_periods_do_not_overlap(data):
    _, _, contracts, *_ = data
    by_unit = defaultdict(list)
    for c in contracts:
        by_unit[c["unit_id"]].append(c)
    for unit_contracts in by_unit.values():
        unit_contracts.sort(key=lambda c: c["valid_from"])
        for earlier, later in zip(unit_contracts, unit_contracts[1:]):
            assert earlier["valid_to"] is not None
            assert earlier["valid_to"] < later["valid_from"]


def test_active_bookings_never_overlap(data):
    *_, bookings, _ = data
    nights = defaultdict(set)
    for b in bookings:
        if "cancelled_on" in b:
            continue
        stay_nights = b.get("modified_nights") or (b["check_out"] - b["check_in"]).days
        for i in range(stay_nights):
            night = b["check_in"] + timedelta(days=i)
            assert night not in nights[b["unit_id"]], b["reservation_id"]
            nights[b["unit_id"]].add(night)


def test_bookings_are_made_before_check_in(data):
    *_, bookings, _ = data
    assert all(b["booked_on"] <= b["check_in"] for b in bookings)


def test_every_reservation_starts_with_a_created_event(data):
    *_, events = data
    first_event = {}
    for e in events:   # events are sorted by event_ts
        first_event.setdefault(e["reservation_id"], e["event_type"])
    assert set(first_event.values()) == {"booking_created"}