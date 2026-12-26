"""Synthetic operating days, 1 January through 30 June 2025."""

from datetime import datetime, timedelta, UTC
from zoneinfo import ZoneInfo
from random import Random
from cityflow.db import connect
from cityflow.config import load_settings


def reserve(sku, key, qty):
    if qty <= 0:
        raise ValueError("quantity")
    with connect() as db:
        if not db.execute(
            "update ops.stock set available=available-%s where sku=%s and available>=%s",
            (qty, sku, qty),
        ).rowcount:
            return False
        db.execute("insert into ops.reservation values(%s,%s,%s)", (key, sku, qty))
        return True


def release(key):
    with connect() as db:
        return bool(
            db.execute(
                """with r as (update ops.reservation set released=true where id=%s and not released returning sku,qty)
  update ops.stock s set available=available+r.qty from r where s.sku=r.sku""",
                (key,),
            ).rowcount
        )


def dispatch(required, approved):
    if required and not approved:
        raise ValueError("approval required")
    return "driver_assigned"


PATHS = {
    "bike": "submitted driver_assigned driver_arrived trip_started completed",
    "grocery": "submitted stock_reserved picking_started picked driver_assigned picked_up completed",
    "pharmacy": "submitted review_required review_approved driver_assigned picked_up completed",
    "courier": "submitted driver_assigned pickup_scanned handed_off completed",
}


def generate(seed=7, days=181):
    rng = Random(seed)
    start = datetime(2025, 1, 1, tzinfo=ZoneInfo(load_settings().timezone)).astimezone(
        UTC
    )
    data = {
        k: []
        for k in "event ledger basket_line catalog_view stock_snapshot quote rider_interval".split()
    }

    def add(table, **row):
        data[table].append(dict(row, is_synthetic=True))

    for day in range(days):
        date = start + timedelta(days=day)
        for z in range(5):
            zone = f"Z{z}"
            for state, hour, end in [
                ("available", 7, 9),
                ("busy", 9, 12),
                ("assigned", 12, 13),
                ("available", 13, 20),
            ]:
                add(
                    "rider_interval",
                    rider_id=f"R{z}",
                    zone=zone,
                    state=state,
                    eligible=list(PATHS),
                    start=(date + timedelta(hours=hour)).isoformat(),
                    end=(date + timedelta(hours=end)).isoformat(),
                )
            for i in range(rng.randint(5, 10)):
                key = f"Q{day}_{z}_{i}"
                service = rng.choice(list(PATHS))
                hour = rng.choice([8, 8, 9, 12, 17, 18, 18, 19, rng.randrange(24)])
                t = date + timedelta(hours=hour, minutes=rng.randrange(60))

                def stamp(minutes):
                    return (t + timedelta(minutes=minutes)).isoformat()

                km = rng.randint(1, 14)
                duration = (
                    8 + km * 2 + int(service == "grocery") * 12 + rng.randint(0, 8)
                )
                customer = f"C{rng.randrange(600)}"
                p = dict(
                    customer_id=customer,
                    pickup_zone=zone,
                    destination_zone=f"Z{rng.randrange(5)}",
                    original_promise=stamp(35),
                    distance_km=km,
                    quote_id=key,
                )
                add(
                    "quote",
                    request_id=key,
                    quote_id=key,
                    service=service,
                    customer_id=customer,
                    zone=zone,
                    at=stamp(-2),
                    amount="20.00",
                    currency="INR",
                )
                path = PATHS[service].split()
                if service == "courier":
                    p.update(
                        window_start=stamp(0),
                        window_end=stamp(18),
                        parcel_class="small",
                    )
                if service == "pharmacy":
                    p.update(approval_required=True)
                    if rng.random() < 0.1:
                        path = [
                            "submitted",
                            "review_required",
                            "review_rejected",
                            "failed",
                        ]
                    else:
                        dispatch(True, True)
                if rng.random() < 0.15:
                    path = ["submitted", "cancelled"]
                if service == "grocery":
                    add(
                        "basket_line",
                        request_id=key,
                        line_id="1",
                        sku="S",
                        quantity=1,
                        store=zone,
                        unit_price="10.00",
                    )
                    add(
                        "catalog_view",
                        view_id=key,
                        customer_id=customer,
                        store=zone,
                        sku="S",
                        at=stamp(-3),
                    )
                    add(
                        "stock_snapshot",
                        store=zone,
                        sku="S",
                        at=stamp(0),
                        available=0 if path[-1] == "cancelled" else 5,
                        reserved=0,
                    )
                for j, event in enumerate(path):
                    when = stamp(duration * j // (len(path) - 1))
                    payload = (
                        p
                        if not j
                        else (
                            dict(eta=stamp(duration + 2))
                            if event == "driver_assigned"
                            else {}
                        )
                    )
                    if event == "completed" and service == "courier":
                        payload["confirmation_id"] = key
                    extra = {}
                    if event == "driver_assigned":
                        extra["rider_id"] = f"R{z}"
                    if event in ("failed", "cancelled"):
                        extra["reason"] = (
                            "review_rejected"
                            if event == "failed"
                            else "cancelled_by_customer"
                        )
                    add(
                        "event",
                        source="sim",
                        request_id=key,
                        event_id=f"{key}_{j}",
                        service=service,
                        event_type=event,
                        event_time_utc=when,
                        ingested_at=when,
                        source_updated_at=when,
                        payload=payload,
                        **extra,
                    )
                for category, amount in (
                    [("fee", "20.00"), ("payout", "-12.00")]
                    if path[-1] == "completed"
                    else [("processing", "-1.00")]
                ):
                    add(
                        "ledger",
                        request_id=key,
                        entry_id=key + category,
                        category=category,
                        amount=amount,
                        posted_at=stamp(duration),
                        currency="INR",
                    )
    return data
