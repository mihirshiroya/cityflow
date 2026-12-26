from collections import defaultdict
from datetime import datetime
from psycopg.types.json import Jsonb
from cityflow.ingest import reject
from cityflow.simulator import PATHS
from cityflow.config import load_settings

TERMINAL = {"completed", "cancelled", "failed"}


def allowed(service, prev, p):
    if prev is None:
        return {"submitted"}
    if prev in TERMINAL:
        return set()
    if prev == "review_rejected":
        return {"failed"}
    path = PATHS[service].split()
    edges = defaultdict(set)
    for a, b in zip(path, path[1:]):
        edges[a].add(b)
    if service == "bike":
        edges["driver_assigned"].add("driver_unassigned")
        edges["driver_unassigned"].add("driver_assigned")
    if service == "pharmacy":
        if not p.get("approval_required", True):
            edges["submitted"] = {"review_not_required"}
        edges["review_not_required"].add("driver_assigned")
        edges["review_required"].add("review_rejected")
    if service == "grocery":
        edges["picking_started"].add("substitution_applied")
    if service == "courier":
        edges["pickup_scanned"].add("handoff_failed")
        edges["handoff_failed"].add("handoff_retried")
        edges["handoff_retried"].update(["handed_off", "handoff_failed"])
    return edges[prev] | {"cancelled", "failed"}


def rebuild(events, prior=None):
    state = dict(status=None, attempts=0, missed_window=False, valid=[])
    bad = []
    for e in sorted(
        events,
        key=lambda x: (
            datetime.fromisoformat(x["event_time_utc"]),
            x["source"],
            x["event_id"],
        ),
    ):
        name = e["event_type"]
        service = e["service"]
        when = e["event_time_utc"]
        if (
            service != state.get("service", service)
            or name not in allowed(service, state["status"], state)
            or (
                prior
                and prior["status"] in TERMINAL
                and name in TERMINAL
                and prior["status"] != name
            )
        ):
            bad.append(e)
            continue
        if name == "submitted":
            state.update(e["payload"], booked=when, service=service)
        if name == "driver_assigned":
            state["attempts"] += 1
            state["rider"] = e.get("rider_id")
        if name == "driver_unassigned":
            state["rider"] = None
        if name == "pickup_scanned" and "window_end" in state:
            state["missed_window"] = (
                not datetime.fromisoformat(state["window_start"])
                <= datetime.fromisoformat(when)
                <= datetime.fromisoformat(state["window_end"])
            )
        if name in TERMINAL:
            state.update(finished=when, reason=e.get("reason"))
            if state["status"] == "review_rejected":
                rule = load_settings().review_rejection
                name = rule.outcome
                state["reason"] = rule.reason
        if "eta" in e["payload"]:
            state["eta"] = e["payload"]["eta"]
        if name != "substitution_applied":
            state.update(status=name, changed=when)
        state["valid"].append([e["source"], e["event_id"]])
    if prior and prior["status"] in TERMINAL and state["status"] != prior["status"]:
        return prior, bad
    return state, bad


def validate(db, ids):
    if not ids:
        return
    groups = defaultdict(list)
    for key, e in db.execute(
        "select request_id,payload from staging.events where request_id=any(%s)",
        (list(ids),),
    ):
        groups[key].append(e)
    prior = dict(
        db.execute(
            "select request_id,state from staging.requests where request_id=any(%s)",
            (list(ids),),
        ).fetchall()
    )
    for key, events in groups.items():
        state, bad = rebuild(events, prior.get(key))
        for e in bad:
            reject(db, e["source"] + ":" + e["event_id"], "invalid transition", e)
        if state["status"]:
            db.execute(
                "insert into staging.requests values(%s,%s) on conflict(request_id) do update set state=excluded.state",
                (key, Jsonb(state)),
            )
