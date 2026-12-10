from datetime import date, timedelta

BEDROOMS = {"studio": 0, "1br": 1, "2br": 2}


def random_date(rng, start, end):
    return start + timedelta(days=rng.randint(0, (end - start).days))


def weighted_choice(rng, options, key=None):
    names = list(options)
    weights = [options[n][key] if key else options[n] for n in names]
    return rng.choices(names, weights=weights, k=1)[0]


def generate_owners(cfg, rng):
    history_start = date.fromisoformat(cfg["simulation"]["history_start"])
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    owners = []

    # largest owners first, so they still fit into one neighborhood
    for unit_count, owner_count in sorted(cfg["owners"]["units_per_owner"].items(), reverse=True):
        for _ in range(owner_count):
            if rng.random() < 0.5:
                joined = random_date(rng, date(2021, 1, 1), history_start - timedelta(days=1))
            else:
                joined = random_date(rng, history_start, as_of - timedelta(days=60))
            owners.append({
                "owner_id": f"OWN-{len(owners) + 1:03d}",
                "unit_count": int(unit_count),
                "package": weighted_choice(rng, cfg["owners"]["package_mix"]),
                "joined_at": joined,
            })
    return owners


def assign_neighborhoods(cfg, owners, rng):
    capacity = {name: nb["units"] for name, nb in cfg["neighborhoods"].items()}
    for owner in owners:
        fits = {name: cap for name, cap in capacity.items() if cap >= owner["unit_count"]}
        if not fits:
            raise ValueError(f"no neighborhood has room for {owner['owner_id']}")
        name = weighted_choice(rng, fits)
        owner["neighborhood"] = name
        capacity[name] -= owner["unit_count"]


def generate_units(cfg, owners, rng):
    units = []
    for owner in owners:
        nb = cfg["neighborhoods"][owner["neighborhood"]]
        for _ in range(owner["unit_count"]):
            unit_type = weighted_choice(rng, cfg["unit_types"], key="share")
            ut = cfg["unit_types"][unit_type]
            price_factor = nb["price"] * rng.uniform(0.9, 1.1)
            units.append({
                "unit_id": f"UNIT-{len(units) + 1:03d}",
                "owner_id": owner["owner_id"],
                "neighborhood": owner["neighborhood"],
                "unit_type": unit_type,
                "bedrooms": BEDROOMS[unit_type],
                "max_guests": ut["max_guests"],
                "beach_distance_m": rng.randint(*nb["beach_m"]),
                "sea_view": rng.random() < 0.35,
                "has_parking": rng.random() < 0.5,
                "price_low": round(ut["price_low"] * price_factor),
                "price_high": round(ut["price_high"] * price_factor),
                "listed_since": owner["joined_at"],
            })
    return units


def generate_contracts(cfg, owners, units, rng):
    packages = cfg["company"]["packages"]
    switch_rate = cfg["owners"]["package_switch_rate"]
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    owner_by_id = {o["owner_id"]: o for o in owners}

    switch_dates = {}
    for o in owners:
        eligible = o["package"] == "full_service" and (as_of - o["joined_at"]).days > 240
        if eligible and rng.random() < switch_rate:
            switch_dates[o["owner_id"]] = random_date(
                rng, o["joined_at"] + timedelta(days=180), as_of - timedelta(days=30)
            )

    contracts = []

    def add(unit, package, valid_from, valid_to):
        contracts.append({
            "contract_id": f"CON-{len(contracts) + 1:04d}",
            "unit_id": unit["unit_id"],
            "owner_id": unit["owner_id"],
            "package": package,
            "fee_pct": packages[package]["fee_pct"],
            "includes_cleaning": packages[package]["includes_cleaning"],
            "valid_from": valid_from,
            "valid_to": valid_to,     # empty = currently active
        })

    for unit in units:
        owner = owner_by_id[unit["owner_id"]]
        switch_date = switch_dates.get(owner["owner_id"])
        if switch_date:
            add(unit, "booking_only", owner["joined_at"], switch_date - timedelta(days=1))
            add(unit, "full_service", switch_date, None)
        else:
            add(unit, owner["package"], owner["joined_at"], None)
    return contracts