import json
from datetime import datetime, timedelta
from functools import lru_cache
from jsonschema import Draft202012Validator, FormatChecker
from psycopg.types.json import Jsonb
from cityflow.config import ROOT, load_settings


@lru_cache
def validator():
    return Draft202012Validator(
        json.loads((ROOT / "docs/contracts/event.schema.json").read_text()),
        format_checker=FormatChecker(),
    )


def land(db, batch_id, source, feeds):
    with db.transaction():
        if not db.execute(
            "insert into raw.event_batch(batch_id,source) values(%s,%s) on conflict do nothing",
            (batch_id, source),
        ).rowcount:
            return
        for table, rows in feeds.items():
            if (
                table
                not in "event ledger basket_line stock_snapshot rider_interval quote catalog_view".split()
            ):
                raise ValueError(table)
            with db.cursor().copy(
                f"copy raw.{table}(batch_id,payload) from stdin"
            ) as copy:
                for row in rows:
                    if row.get("is_synthetic") is False:
                        raise ValueError("synthetic only")
                    copy.write_row((batch_id, Jsonb(row)))


def reject(db, ref, reason, row):
    db.execute(
        "insert into ops.exception_queue(source_ref,reason,payload) values(%s,%s,%s) on conflict do nothing",
        (ref, reason, Jsonb(row)),
    )


def process(db, source, rebuild):
    with db.transaction():
        last = db.execute(
            "select watermark from ops.checkpoint where source=%s for update", (source,)
        ).fetchone()
        cutoff = (
            last[0] - timedelta(hours=load_settings().replay_hours) if last else None
        )
        latest = last[0] if last else None
        seen = {
            key: row
            for key, row in db.execute(
                "select event_id,payload from staging.events where source=%s", (source,)
            )
        }
        pending = []
        affected = set()
        for batch, arrival, e in db.execute(
            "select batch_id,arrival,payload from raw.event join raw.event_batch using(batch_id) where source=%s order by arrival",
            (source,),
        ):
            ref = f"{batch}:{arrival}"
            try:
                updated = datetime.fromisoformat(e.get("source_updated_at", ""))
            except (ValueError, TypeError):
                updated = None
            if updated and updated.tzinfo and cutoff and updated < cutoff:
                continue
            if e.get("source") != source or not validator().is_valid(e):
                reject(db, ref, "schema", e)
                continue
            key = e["event_id"]
            if key in seen:
                if seen[key] != e:
                    reject(db, ref, "conflicting event", e)
                continue
            seen[key] = e
            latest = max(latest or updated, updated)
            affected.add(e["request_id"])
            pending.append((source, key, e["request_id"], Jsonb(e)))
        with db.cursor().copy(
            "copy staging.events(source,event_id,request_id,payload) from stdin"
        ) as copy:
            for row in pending:
                copy.write_row(row)
        rebuild(db, affected)
        if latest:
            db.execute(
                "insert into ops.checkpoint values(%s,%s) on conflict(source) do update set watermark=excluded.watermark",
                (source, latest),
            )
