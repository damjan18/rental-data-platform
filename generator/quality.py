import copy
from datetime import date, datetime, timedelta


def _local_date_format(iso_date):
    return date.fromisoformat(iso_date).strftime("%d.%m.%Y")


def inject_quality_issues(cfg, events, rng):
    """Adds the problems real channel feeds have. Returns (received_date, event) pairs."""
    dq = cfg["data_quality"]
    as_of = date.fromisoformat(cfg["simulation"]["as_of_date"])
    delivered = []

    for event in events:
        event = copy.deepcopy(event)
        received = datetime.fromisoformat(event["event_ts"]).date()

        if rng.random() < dq["late_events"]:
            received += timedelta(days=rng.randint(1, 5))
        if rng.random() < dq["bad_date_format"]:
            event["check_in"] = _local_date_format(event["check_in"])
            event["check_out"] = _local_date_format(event["check_out"])
        if rng.random() < dq["null_country"]:
            event["guest"]["country"] = None

        delivered.append((received, event))
        if rng.random() < dq["duplicate_events"]:
            delivered.append((received + timedelta(days=rng.randint(0, 1)), copy.deepcopy(event)))

    # anything received after the snapshot date has not arrived yet
    return [(day, e) for day, e in delivered if day <= as_of]