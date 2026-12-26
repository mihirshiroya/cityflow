"""Point-in-time synthetic backtest. Models stay offline."""

import numpy as np
from datetime import timedelta
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from cityflow.config import load_settings, ROOT
from cityflow.db import connect, initialize


def frame(db, sql, params=None):
    c = db.execute(sql, params)
    return pd.DataFrame(c.fetchall(), columns=[d.name for d in c.description])


def backlog(starts, ends):
    return np.searchsorted(np.sort(starts), starts) - np.searchsorted(
        np.sort(ends.dropna()), starts, side="right"
    )


def demand_features(df):
    d = df.sort_values(["zone", "service", "h"]).copy()
    for lag in (24, 168):
        d[f"lag{lag}"] = d.groupby(["zone", "service"]).jobs.shift(lag)
    return d


def loss(y, p, kind):
    errors = np.abs(y - p)
    if kind == "eta":
        return errors.mean()
    return errors.sum() / y.sum() if y.sum() else np.inf


@threadpool_limits.wrap(limits=2)
def fit(d, kind, cols, cutoff):
    t = d.h.dt.tz_convert(load_settings().timezone)
    d = d.assign(hour=t.dt.hour, weekday=t.dt.weekday)
    x = pd.get_dummies(d[cols + ["zone", "service", "hour", "weekday"]], dtype=float)
    y = d.label.astype(float)
    tune = cutoff - timedelta(days=42)
    test = cutoff - timedelta(days=21)
    train = d.known.lt(tune)
    valid = d.h.ge(tune) & d.known.lt(test)
    hold = d.h.ge(test) & d.known.le(cutoff) & d.h.lt(cutoff)
    if not all(mask.any() for mask in [train, valid, hold]):
        raise ValueError("insufficient history")

    def model(leaves):
        return HistGradientBoostingRegressor(
            max_leaf_nodes=leaves, max_iter=50, early_stopping=False, random_state=7
        )

    def evaluate(leaves):
        m = model(leaves).fit(x[train], y[train])
        return loss(y[valid], m.predict(x[valid]).clip(0), kind)

    best = min([7, 15], key=evaluate)
    history = d.known.lt(test)
    m = model(best).fit(x[history], y[history])
    sample = d[hold].copy()
    sample["model"] = m.predict(x[hold]).clip(0)

    def baseline(rows, hist):
        if kind == "demand":
            return rows.lag168
        med = hist.groupby(["service", "zone"]).label.median()
        return rows.join(med.rename("base"), on=["service", "zone"]).base.fillna(
            hist.label.median()
        )

    sample["baseline"] = baseline(sample, d[history])

    def metrics(g):
        return [loss(g.label, g[k], kind) for k in ["baseline", "model"]]

    b, c = metrics(sample)
    win = c < b and all(
        v <= u for u, v in map(metrics, [g for _, g in sample.groupby("service")])
    )
    lines = [
        f'## {kind} — {"challenger" if win else "baseline"} selected',
        f"Tune from {tune}, test from {test}, {len(sample)} rows. Best leaves {best}.",
        "",
        "| Service | Baseline | Challenger |",
        "|---|---:|---:|",
    ]
    for key, g in [("All", sample), *sample.groupby("service")]:
        u, v = metrics(g)
        lines.append(f"| {key} | {u:.4f} | {v:.4f} |")
    for k in ["baseline", "model"]:
        err = sample[k] - sample.label
        stat = (
            f"P90 absolute minutes {err.abs().quantile(.90):.3f}"
            if kind == "eta"
            else f"peak mean signed jobs {err[sample.hour.isin([8,9,17,18,19])].mean():.4f}"
        )
        lines.append(f"\n{k} {stat}")
    if kind == "eta":
        out = sample.copy()
        out["value"] = sample["model" if win else "baseline"]
        out["origin"] = out.h
    else:
        out = d[d.h >= cutoff].copy()
        out["value"] = (
            model(best)
            .fit(x[d.h < cutoff], y[d.h < cutoff])
            .predict(x.loc[out.index])
            .clip(0)
            if win
            else out.lag168
        )
        out["origin"] = cutoff
    out["version"] = ("boost" if win else "baseline") + "-v1"
    return out, "\n".join(lines)


def save(db, kind, out):
    with db.cursor() as c:
        c.executemany(
            """insert into ml.score(kind,version,cutoff,target,entity,zone,service,value)
   values(%s,%s,%s,%s,%s,%s,%s,%s) on conflict(kind,version,cutoff,target,entity)
   do update set value=excluded.value""",
            [
                (
                    kind,
                    r.version,
                    r.origin,
                    r.h,
                    r.entity,
                    r.zone,
                    r.service,
                    float(r.value),
                )
                for r in out.itertuples()
            ],
        )


def score(db, schema="mart"):
    if schema not in ("mart", "candidate"):
        raise ValueError(schema)
    req = frame(
        db,
        f"select request_id entity,zone,service,booked h,finished,status,distance_km::float km from {schema}.mart_request order by booked,request_id",
    )
    req["backlog"] = req.groupby("zone").h.transform(
        lambda s: backlog(s, req.loc[s.index, "finished"])
    )
    shifts = frame(
        db,
        "select zone,starts,ends from core.fact_rider_interval where state='available'",
    )
    req["available"] = 0
    for z, g in shifts.groupby("zone"):
        times = req.loc[req.zone == z, "h"]
        req.loc[times.index, "available"] = np.searchsorted(
            np.sort(g.starts), times, "right"
        ) - np.searchsorted(np.sort(g.ends), times, "right")
    eta = req[req.status == "completed"].copy()
    eta["label"] = (eta.finished - eta.h).dt.total_seconds() / 60
    eta["known"] = eta.finished
    demand = frame(db, f"select zone,service,h,jobs from {schema}.mart_zone_hour")
    if demand.jobs.isna().any():
        raise ValueError("missing demand feed")
    cutoff = demand.h.max() + timedelta(hours=1)
    future = demand[demand.h >= cutoff - timedelta(days=1)].copy()
    future.h += timedelta(days=1)
    future.jobs = np.nan
    d = (
        demand_features(pd.concat([demand, future], ignore_index=True))
        .dropna(subset=["lag168"])
        .copy()
    )
    d["label"] = d.jobs
    d["known"] = d.h + timedelta(hours=1)
    d["entity"] = d.zone + "-" + d.service
    report = [
        "# Synthetic backtest",
        "ETA uses MAE in minutes against service-zone median. Demand uses absolute error divided by volume against last week. Require improvement overall and no service regression. No business impact inferred.",
    ]
    for kind, df, cols in [
        ("eta", eta, ["km", "backlog", "available"]),
        ("demand", d, ["lag24", "lag168"]),
    ]:
        out, section = fit(df, kind, cols, cutoff)
        save(db, kind, out)
        report.append(section)
    return "\n\n".join(report) + "\n"


if __name__ == "__main__":
    with connect() as db:
        initialize(db)
        (ROOT / "docs/model_evaluation.md").write_text(score(db))
