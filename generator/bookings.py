import uuid
from datetime import date, datetime, time, timedelta

from generator.dimensions import random_date, weighted_choice


def generate_owner_blocks(cfg, units, rng):
    history_start = date.fromisoformat(cfg["simulation"]["history_start"])
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    horizon = as_of + timedelta(days=cfg["bookings"]["future_horizon_days"])
    avg_nights = cfg["owners"]["owner_block_nights_per_year"]
    blocks = []

    for unit in units:
        for year in range(history_start.year, horizon.year + 1):
            if rng.random() > 0.6:
                continue
            start = random_date(rng, date(year, 5, 1), date(year, 10, 15))
            if start < unit["listed_since"]:
                continue
            nights = max(3, round(rng.gauss(avg_nights, 3)))
            blocks.append({
                "unit_id": unit["unit_id"],
                "start_date": start,
                "end_date": start + timedelta(days=nights),   # exclusive
            })
    return blocks


class GuestPool:
    """Keeps every guest created so far, so some of them can come back."""

    def __init__(self, cfg, rng):
        self.cfg = cfg
        self.rng = rng
        self.guests = []

    def pick(self):
        if self.guests and self.rng.random() < self.cfg["bookings"]["repeat_guest_rate"]:
            return self.rng.choice(self.guests), True
        n = len(self.guests) + 1
        guest = {
            "guest_id": f"G-{n:06d}",
            "email": f"guest{n}@example.com",
            "country": weighted_choice(self.rng, self.cfg["guest_countries"], key="share"),
        }
        self.guests.append(guest)
        return guest, False


def nightly_rate(cfg, unit, night):
    season = cfg["seasonality"][night.month - 1]
    rate = unit["price_low"] + (unit["price_high"] - unit["price_low"]) * season
    if night.weekday() in (4, 5):   # Friday and Saturday nights
        rate *= 1 + cfg["bookings"]["weekend_uplift"]
    return rate


def guest_count(unit, rng):
    total = min(unit["max_guests"], rng.choice([1, 2, 2, 2, 3, 4, 4, 5, 6]))
    children = rng.randint(0, total - 2) if total > 2 else 0
    return total - children, children


def generate_bookings(cfg, units, blocks, rng):
    b = cfg["bookings"]
    history_start = date.fromisoformat(cfg["simulation"]["history_start"])
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    horizon = as_of + timedelta(days=b["future_horizon_days"])
    guests = GuestPool(cfg, rng)

    blocked = {}
    for blk in blocks:
        days = (blk["end_date"] - blk["start_date"]).days
        for i in range(days):
            blocked.setdefault(blk["unit_id"], set()).add(blk["start_date"] + timedelta(days=i))

    bookings = []
    for unit in units:
        nb = cfg["neighborhoods"][unit["neighborhood"]]
        unit_blocked = blocked.get(unit["unit_id"], set())
        day = max(unit["listed_since"], history_start)
        # after a cancellation the dates reopen, but only for bookings made after it
        reopened_after, reopened_until = None, None

        while day < horizon:
            demand = cfg["seasonality"][day.month - 1] * nb["demand"]
            start_probability = min(1.0, b["intensity"] * demand ** 1.5)
            if day in unit_blocked or rng.random() >= start_probability:
                day += timedelta(days=1)
                continue

            guest, is_repeat = guests.pick()
            profile = cfg["guest_countries"][guest["country"]]

            nights = max(1, min(21, round(rng.gauss(profile["nights"], profile["nights"] * 0.4))))
            for i in range(1, nights):
                if day + timedelta(days=i) in unit_blocked:
                    nights = i
                    break
            check_out = day + timedelta(days=nights)

            lead = min(365, round(rng.expovariate(1 / profile["lead_days"])))
            booked_on = max(day - timedelta(days=lead), unit["listed_since"])
            if reopened_until and day < reopened_until:
                booked_on = max(booked_on, reopened_after)
            if booked_on > day:
                day += timedelta(days=1)
                continue
            if booked_on > as_of:
                # this stay would be booked after the snapshot date, so it is not in the data yet
                day = check_out
                continue

            if is_repeat and rng.random() < b["repeat_guest_direct_share"]:
                channel = "direct"
            else:
                channel = weighted_choice(rng, cfg["channels"], key="share")

            non_refundable = rng.random() < b["non_refundable_share"]
            gross = sum(nightly_rate(cfg, unit, day + timedelta(days=i)) for i in range(nights))
            gross *= rng.uniform(0.95, 1.05)
            if non_refundable:
                gross *= 1 - b["non_refundable_discount"]
            adults, children = guest_count(unit, rng)

            booking = {
                "reservation_id": f"RES-{len(bookings) + 1:06d}",
                "unit_id": unit["unit_id"],
                "channel": channel,
                "guest": guest,
                "booked_on": booked_on,
                "check_in": day,
                "check_out": check_out,
                "adults": adults,
                "children": children,
                "gross_amount": round(gross, 2),
                "cancellation_policy": "non_refundable" if non_refundable else "flexible",
            }

            cancel_probability = profile["cancel"] * (0.3 if non_refundable else 1.5) * (1 + lead / 180)
            if rng.random() < cancel_probability:
                cancelled_on = random_date(rng, booked_on, day)
                if cancelled_on <= as_of:
                    booking["cancelled_on"] = cancelled_on
                    bookings.append(booking)
                    reopened_after, reopened_until = cancelled_on + timedelta(days=1), check_out
                    day += timedelta(days=1)
                    continue

            if nights > 2 and rng.random() < b["modification_rate"]:
                modified_on = random_date(rng, booked_on, day)
                if modified_on <= as_of:
                    booking["modified_on"] = modified_on
                    booking["modified_nights"] = nights - rng.randint(1, 2)

            if day <= as_of and rng.random() < b["no_show_rate"]:
                booking["no_show"] = True

            bookings.append(booking)
            day = check_out

    return bookings


def _event_time(rng, day, not_before=None):
    ts = datetime.combine(day, time(rng.randint(7, 23), rng.randint(0, 59), rng.randint(0, 59)))
    if not_before and ts <= not_before:
        ts = not_before + timedelta(minutes=rng.randint(5, 600))
    return ts


def bookings_to_events(cfg, bookings, rng):
    channels = cfg["channels"]
    tax = cfg["tourist_tax_per_person_night"]
    events = []

    for bk in bookings:
        def add(event_type, ts, nights=None):
            original_nights = (bk["check_out"] - bk["check_in"]).days
            nights = nights or original_nights
            gross = round(bk["gross_amount"] * nights / original_nights, 2)
            events.append({
                "event_id": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                "event_type": event_type,
                "event_ts": ts.isoformat(),
                "reservation_id": bk["reservation_id"],
                "channel": bk["channel"],
                "unit_id": bk["unit_id"],
                "check_in": bk["check_in"].isoformat(),
                "check_out": (bk["check_in"] + timedelta(days=nights)).isoformat(),
                "adults": bk["adults"],
                "children": bk["children"],
                "guest": dict(bk["guest"]),
                "pricing": {
                    "currency": "EUR",
                    "gross_amount": gross,
                    "commission_amount": round(gross * channels[bk["channel"]]["commission_pct"], 2),
                    "tourist_tax": round(bk["adults"] * nights * tax, 2),
                },
                "cancellation_policy": bk["cancellation_policy"],
            })

        created_ts = _event_time(rng, bk["booked_on"])
        add("booking_created", created_ts)
        if "modified_on" in bk:
            add("booking_modified", _event_time(rng, bk["modified_on"], created_ts), bk["modified_nights"])
        if "cancelled_on" in bk:
            add("booking_cancelled", _event_time(rng, bk["cancelled_on"], created_ts))
        if bk.get("no_show"):
            add("booking_no_show", _event_time(rng, bk["check_in"], created_ts), bk.get("modified_nights"))

    events.sort(key=lambda e: e["event_ts"])
    return events