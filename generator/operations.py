import bisect
from collections import defaultdict
from datetime import date, datetime, time, timedelta

from generator.dimensions import weighted_choice

SUMMER_MONTHS = (6, 7, 8, 9)


def completed_stays(cfg, bookings):
    """Stays that actually happened and ended before the snapshot date."""
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    stays = []
    for bk in bookings:
        if "cancelled_on" in bk or bk.get("no_show"):
            continue
        nights = bk.get("modified_nights") or (bk["check_out"] - bk["check_in"]).days
        check_out = bk["check_in"] + timedelta(days=nights)
        if check_out <= as_of:
            stays.append({**bk, "check_out": check_out, "nights": nights})
    return stays


def _package_on(contracts_by_unit, unit_id, day):
    for c in contracts_by_unit[unit_id]:
        if c["valid_from"] <= day and (c["valid_to"] is None or day <= c["valid_to"]):
            return c["package"]
    return None


def generate_cleanings(cfg, stays, units, contracts, rng):
    c = cfg["cleaning"]
    extra = c["extra_cleaning"]
    unit_by_id = {u["unit_id"]: u for u in units}
    contracts_by_unit = defaultdict(list)
    for con in contracts:
        contracts_by_unit[con["unit_id"]].append(con)

    # the company cleans only full-service units; booking-only owners clean themselves
    tasks = defaultdict(list)
    for stay in stays:
        if _package_on(contracts_by_unit, stay["unit_id"], stay["check_out"]) != "full_service":
            continue
        unit = unit_by_id[stay["unit_id"]]
        tasks[stay["check_out"]].append(("turnover", stay, unit))

        probability = extra["base_probability"] + extra["per_night_above_5"] * max(0, stay["nights"] - 5)
        if stay["nights"] >= 3 and rng.random() < probability:
            day = stay["check_in"] + timedelta(days=rng.randint(1, stay["nights"] - 1))
            tasks[day].append(("extra", stay, unit))

    cleanings = []
    for day in sorted(tasks):
        day_tasks = tasks[day]
        rng.shuffle(day_tasks)
        per_cleaner = -(-len(day_tasks) // c["cleaners"])   # ceiling division
        rushed = per_cleaner > c["rush_threshold"]

        for i, (cleaning_type, stay, unit) in enumerate(day_tasks):
            minutes = c["minutes_per_turnover"][unit["unit_type"]]
            if cleaning_type == "extra":
                minutes *= 0.6
            if rushed:
                minutes *= c["rush_factor"]
            cleanings.append({
                "cleaning_id": f"CLN-{len(cleanings) + 1:06d}",
                "unit_id": unit["unit_id"],
                "reservation_id": stay["reservation_id"],
                "cleaning_date": day,
                "cleaning_type": cleaning_type,
                "cleaner_id": f"CL-{i % c['cleaners'] + 1:02d}",
                "duration_min": round(minutes * rng.uniform(0.9, 1.1)),
                "cost": c["cost_per_turnover"][unit["unit_type"]] if cleaning_type == "turnover" else extra["cost"],
                "guest_charge": extra["guest_price"] if cleaning_type == "extra" else 0,
            })
    return cleanings


def generate_maintenance(cfg, stays, rng):
    m = cfg["maintenance"]
    tickets = []
    for stay in stays:
        summer = stay["check_in"].month in SUMMER_MONTHS
        probability = m["issue_rate_per_stay"] * (m["summer_multiplier"] if summer else 1)
        if rng.random() >= probability:
            continue

        categories = {
            name: cat["share"] * (3 if summer and name == "air_conditioning" else 1)
            for name, cat in m["categories"].items()
        }
        category = weighted_choice(rng, categories)
        opened = datetime.combine(
            stay["check_in"] + timedelta(days=rng.randint(0, stay["nights"] - 1)),
            time(rng.randint(8, 22), rng.randint(0, 59)),
        )
        hours_to_fix = min(72, rng.expovariate(1 / 8))
        tickets.append({
            "ticket_id": f"TCK-{len(tickets) + 1:05d}",
            "unit_id": stay["unit_id"],
            "reservation_id": stay["reservation_id"],
            "category": category,
            "opened_at": opened.isoformat(),
            "resolved_at": (opened + timedelta(hours=hours_to_fix)).replace(microsecond=0).isoformat(),
            "cost": round(rng.uniform(*m["categories"][category]["cost"]), 2),
            "paid_by": "owner",
        })
    return tickets


def _clamp(value, low, high):
    return max(low, min(high, value))


def generate_reviews(cfg, stays, units, cleanings, tickets, rng):
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    standard_minutes = cfg["cleaning"]["minutes_per_turnover"]
    unit_by_id = {u["unit_id"]: u for u in units}
    stays_with_issue = {t["reservation_id"] for t in tickets}

    # last turnover cleaning before each stay, per unit
    turnovers = defaultdict(list)
    for cl in cleanings:
        if cl["cleaning_type"] == "turnover":
            turnovers[cl["unit_id"]].append((cl["cleaning_date"], cl["duration_min"]))
    for unit_turnovers in turnovers.values():
        unit_turnovers.sort()

    reviews = []
    for stay in stays:
        if stay["channel"] == "direct" or rng.random() >= cfg["reviews"]["probability"]:
            continue
        submitted = stay["check_out"] + timedelta(days=rng.randint(1, 14))
        if submitted > as_of:
            continue

        unit = unit_by_id[stay["unit_id"]]
        unit_turnovers = turnovers[unit["unit_id"]]
        idx = bisect.bisect_right(unit_turnovers, (stay["check_in"], float("inf"))) - 1

        cleanliness = 9.2 + rng.gauss(0, 0.5)
        if idx < 0 or (stay["check_in"] - unit_turnovers[idx][0]).days > 30:
            cleanliness -= 0.6                        # cleaned by the owner
        elif unit_turnovers[idx][1] < 0.85 * standard_minutes[unit["unit_type"]]:
            cleanliness -= 1.5                        # rushed cleaning before arrival
        location = 9.6 - unit["beach_distance_m"] / 500 + rng.gauss(0, 0.4)
        value = 8.7 + rng.gauss(0, 0.7)
        overall = (cleanliness + location + value) / 3 + rng.gauss(0, 0.2)
        if stay["reservation_id"] in stays_with_issue:
            overall -= 1.2
            value -= 0.8

        scores = {k: _clamp(v, 1, 10) for k, v in
                  {"overall": overall, "cleanliness": cleanliness, "location": location, "value": value}.items()}
        if stay["channel"] == "airbnb":
            scores = {k: _clamp(round(v / 2), 1, 5) for k, v in scores.items()}   # Airbnb uses 1-5 stars
        else:
            scores = {k: round(v, 1) for k, v in scores.items()}

        reviews.append({
            "review_id": f"REV-{len(reviews) + 1:05d}",
            "reservation_id": stay["reservation_id"],
            "channel": stay["channel"],
            "submitted_on": submitted,
            **scores,
        })
    return reviews