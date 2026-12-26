from decimal import Decimal as D
import math
from datetime import timedelta
import pandas as pd
import networkx as nx
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import brier_score_loss
from cityflow.ml.forecast import frame, save
from cityflow.config import load_settings, ROOT
from cityflow.pricing import simulate
from cityflow.db import connect


def capacity(work, roster):
    minutes = 60 * load_settings().target_utilization
    graph = nx.DiGraph()
    graph.add_nodes_from(["start", "end"])
    for service, amount in work.items():
        graph.add_edge("start", service, capacity=D(str(amount)))
    for i, eligible in enumerate(roster):
        graph.add_edge(i, "end", capacity=minutes)
        for service in eligible:
            graph.add_edge(service, i, capacity=minutes)
    total = sum(D(str(v)) for v in work.values())
    matched = nx.maximum_flow_value(
        graph, "start", "end", flow_func=nx.algorithms.flow.edmonds_karp
    )
    return math.ceil(total / minutes), math.ceil((total - matched) / minutes)


def snapshot(d, t):
    past = d[(d.finished <= t) & (d.finished >= (t - timedelta(days=60)))]
    future = d[(d.finished > t) & (d.finished <= t + timedelta(days=30))]
    out = past.groupby("customer_id").agg(
        last=("finished", "max"), frequency=("finished", "size"), spend=("spend", "sum")
    )
    out["recency"] = (t - out["last"]).dt.total_seconds() / 86400
    out["inactive"] = (~out.index.isin(future.customer_id)).astype(int)
    return out


def risk(db, schema, cutoff):
    d = frame(
        db,
        f"select customer_id,finished,net_revenue spend from {schema}.mart_request where status='completed'",
    )
    train, valid, test, current = [
        snapshot(d, cutoff - timedelta(days=i)) for i in [90, 60, 30, 0]
    ]
    cols = ["recency", "frequency", "spend"]

    def fit(c, x):
        return make_pipeline(StandardScaler(), LogisticRegression(C=c)).fit(
            x[cols], x.inactive
        )

    def metrics(x, p):
        top = x.assign(pred=p).nlargest(math.ceil(len(x) / 10), "pred")
        return top.inactive.mean(), brier_score_loss(x.inactive, p)

    best = min(
        [0.01, 1, 10],
        key=lambda c: metrics(valid, fit(c, train).predict_proba(valid[cols])[:, 1])[1],
    )
    model = fit(best, pd.concat([train, valid]))

    def base(x):
        return x.recency.rank(pct=True)

    b = metrics(test, base(test))
    m = metrics(test, model.predict_proba(test[cols])[:, 1])
    win = m[0] > b[0] and m[1] <= b[1]
    out = current.assign(
        entity=current.index,
        origin=cutoff,
        h=cutoff + timedelta(days=30),
        zone=None,
        service=None,
        value=(
            fit(best, pd.concat([train, valid, test])).predict_proba(current[cols])[
                :, 1
            ]
            if win
            else base(current)
        ),
        version="logistic-v1" if win else "recency-percentile-v1",
    )
    save(db, "risk", out)
    return f"""## Customer inactivity

Synthetic 60-day history, 30-day labels. Train, tune and test origins are 90, 60 and 30 days before {cutoff}. Test population {len(test)}. Logistic C {best}.

| Ranking | Top decile precision | Brier score |
|---|---:|---:|
| Recency percentile | {b[0]:.4f} | {b[1]:.4f} |
| Logistic | {m[0]:.4f} | {m[1]:.4f} |

Selected {out.version.iloc[0]}. Percentiles measure rank only. Brier scores compare squared errors against observed inactivity.
"""


def decisions(db, schema="mart"):
    if schema not in ("candidate", "mart"):
        raise ValueError(schema)
    forecast = frame(
        db,
        "select * from ml.score where kind='demand' and cutoff=(select max(cutoff) from ml.score where kind='demand')",
    )
    cutoff = forecast.cutoff.max()
    report = risk(db, schema, cutoff)
    # Synthetic schedule repeats the last observed day. Each rider counts once.
    roster = frame(
        db,
        "select distinct rider_id,zone,h,eligible from core.rider_hour where state!='offline' and h>=%s and h<%s",
        (cutoff - timedelta(days=1), cutoff),
    )
    db.execute(
        f"""create table {schema}.staffing(zone text,target timestamptz,cutoff timestamptz,needed int,scheduled int,gap int,is_synthetic boolean default true)"""
    )
    db.execute(
        f"""create table {schema}.price_scenario(zone text,target timestamptz,version text,price numeric(12,2),flag boolean,cancellation numeric,expected_contribution numeric(12,2),is_synthetic boolean default true)"""
    )
    for (zone, h), group in forecast.groupby(["zone", "target"]):
        staff = roster[(roster.zone == zone) & (roster.h == h - timedelta(days=1))]
        work = {r.service: r.value * 20 for r in group.itertuples()}
        needed, gap = capacity(work, staff.eligible)
        db.execute(
            f"insert into {schema}.staffing values(%s,%s,%s,%s,%s,%s)",
            (zone, h, cutoff, needed, len(staff), gap),
        )
        price, flag = simulate(
            "bike",
            D(10),
            D(2),
            D(5),
            gap > 0,
            len(staff),
            pd.Timestamp.now(tz="UTC") - cutoff
            > timedelta(hours=load_settings().stale_hours),
        )
        for rate in map(D, ["0", ".1", ".2"]):
            db.execute(
                f"insert into {schema}.price_scenario values(%s,%s,'bike-v1',%s,%s,%s,%s)",
                (zone, h, price, flag, rate, (price - D(12)) * (1 - rate) - rate),
            )
    return report
