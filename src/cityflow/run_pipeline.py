"""Run the synthetic warehouse once, or schedule at UTC hour boundaries."""

import argparse
from datetime import datetime, UTC, timedelta
import os
import subprocess
import sys
import time
from psycopg import sql
from cityflow.config import ROOT, load_settings
from cityflow.db import connect, initialize
from cityflow.ingest import land, process
from cityflow.validate import validate
from cityflow.simulator import generate
from cityflow.ml.forecast import score
from cityflow.ml.decisions import decisions

from cityflow.alerts import alert

LOCK = 763342


def build():
    env = dict(
        os.environ,
        DBT_PROFILES_DIR=str(ROOT / "dbt"),
        CITYFLOW_MART="candidate",
        CITYFLOW_TZ=load_settings().timezone,
        CITYFLOW_MIN_CUSTOMERS=str(load_settings().min_customers),
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
    )
    subprocess.run(
        [
            str(
                os.path.join(
                    os.path.dirname(sys.executable),
                    "dbt.exe" if os.name == "nt" else "dbt",
                )
            ),
            "build",
            "--project-dir",
            str(ROOT / "dbt"),
        ],
        cwd=ROOT,
        env=env,
        check=True,
    )


def clear(db, schema):
    # Never cascade into dependent objects. Only managed scratch schemas are disposable.
    if schema not in ("candidate", "cityflow_previous"):
        raise ValueError(schema)
    if not db.execute("select to_regnamespace(%s)", (schema,)).fetchone()[0]:
        return
    if not db.execute(
        "select obj_description(to_regnamespace(%s),'pg_namespace')='CityFlow managed'",
        (schema,),
    ).fetchone()[0]:
        raise ValueError("unmanaged schema")
    for (table,) in db.execute(
        "select tablename from pg_tables where schemaname=%s", (schema,)
    ).fetchall():
        db.execute(
            sql.SQL("drop table {}.{}").format(
                sql.Identifier(schema), sql.Identifier(table)
            )
        )
    db.execute(sql.SQL("drop schema {}").format(sql.Identifier(schema)))


def publish(db, run_id):
    settings = load_settings()
    db.execute(
        """create table candidate.demand as select * from ml.score
 where kind='demand' and cutoff=(select max(cutoff) from ml.score where kind='demand')"""
    )
    db.execute(
        """create table candidate.eta as select * from ml.score where kind='eta'"""
    )
    db.execute(
        """create table candidate.risk_groups as
 with ranked as (select *,ntile(10) over(partition by target,version order by value desc,entity) decile
 from ml.score where kind='risk')
 select cutoff,target,version,decile=1 high_risk,count(*) customers,true is_synthetic
 from ranked group by 1,2,3,4 having count(*)>=%s""",
        (settings.min_customers,),
    )
    db.execute(
        """create table candidate.refresh as select now() published_at,max(updated) cutoff,
 true is_synthetic from core.fact_event"""
    )
    cutoff = db.execute("select cutoff from candidate.refresh").fetchone()[0]
    if (
        cutoff is None
        or db.execute("""select (select count(*) from candidate.demand)<>480
 or (select count(*) from candidate.staffing)<>120
 or (select count(*) from candidate.price_scenario)<>360
 or exists(select from candidate.demand where value<0)
 or not exists(select from candidate.mart_request)""").fetchone()[0]
    ):
        raise ValueError("invalid pilot snapshot")
    stale = datetime.now(UTC) - cutoff > timedelta(hours=settings.stale_hours)
    db.execute("""create table candidate.public_requests as
 select request_id,city,zone,service,booking_date,booked,promise,finished,changed,
 case when service='pharmacy' and finished is null then 'pending' else status end status,
 payouts,incentives,processing,other_costs,net_revenue,contribution,elapsed_minutes,eta,is_synthetic
 from candidate.mart_request""")
    db.execute("""do $$ begin
 if not exists(select from pg_roles where rolname='cityflow_report') then
 create role cityflow_report nologin;
 end if; end $$""")
    db.execute("grant usage on schema candidate to cityflow_report")
    db.execute("""grant select on candidate.public_requests,candidate.mart_supply,
 candidate.mart_zone_hour,candidate.mart_stockouts,candidate.mart_holds,candidate.workforce,
 candidate.baseline,candidate.customer_groups,candidate.refresh,candidate.risk_groups,candidate.staffing,candidate.demand
 to cityflow_report""")
    clear(db, "cityflow_previous")
    db.execute("revoke usage on schema mart from cityflow_report")
    db.execute("alter schema mart rename to cityflow_previous")
    db.execute("comment on schema cityflow_previous is 'CityFlow managed'")
    db.execute("alter schema candidate rename to mart")
    db.execute(
        "update ops.pipeline_run set finished=clock_timestamp(),status='published',detail=%s where id=%s",
        ("stale synthetic feed" if stale else None, run_id),
    )
    return cutoff if stale else None


def run(feeds=None, batch_id="pilot-v1"):
    try:
        stale = execute_pipeline(feeds, batch_id)
    except Exception as exc:
        alert(f"pipeline failed ({type(exc).__name__})")
        raise
    if stale:
        alert(f"stale synthetic feed, cutoff {stale.isoformat()}")


def execute_pipeline(feeds, batch_id):
    with connect() as db:
        db.autocommit = True
        if not db.execute("select pg_try_advisory_lock(%s)", (LOCK,)).fetchone()[0]:
            raise RuntimeError("already running")
        with db.transaction():
            initialize(db)
        run_id = db.execute(
            "insert into ops.pipeline_run(status) values('running') returning id"
        ).fetchone()[0]
        try:
            if feeds is None:
                if not db.execute(
                    "select 1 from raw.event_batch where batch_id=%s", (batch_id,)
                ).fetchone():
                    feeds = generate()
            if feeds is not None:
                land(db, batch_id, "sim", feeds)
            process(db, "sim", validate)
            with db.transaction():
                clear(db, "candidate")
                db.execute("create schema candidate")
                db.execute("comment on schema candidate is 'CityFlow managed'")
            build()
            with db.transaction():
                score(db, "candidate")
                decisions(db, "candidate")
                return publish(db, run_id)
        except Exception as exc:
            db.execute(
                "update ops.pipeline_run set finished=clock_timestamp(),status='failed',detail=%s where id=%s",
                (type(exc).__name__, run_id),
            )
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hourly", action="store_true")
    if not parser.parse_args().hourly:
        run()
    else:
        while True:
            try:
                run()
            except Exception:
                pass  # run already raised an alert. Retry at the next hour.
            time.sleep(3600 - time.time() % 3600)
