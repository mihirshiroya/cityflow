"""Build a portable, credential-free PBIP semantic model from the synthetic marts."""

import base64
from datetime import date, datetime
from decimal import Decimal
import json
import zlib
from cityflow.config import ROOT
from cityflow.db import connect

BI = ROOT / "powerbi"
MODEL = BI / "project/CityFlow.SemanticModel"
TYPES = {
    "string": "type text",
    "boolean": "type logical",
    "dateTime": "type datetime",
    "int64": "Int64.Type",
    "decimal": "Currency.Type",
    "double": "type number",
}
MONEY = "₹#,0.00;(₹#,0.00);₹0.00"
SOURCES = {
    "mart_request": """select request_id,city,zone,service,booking_date,status,finished,promise,changed,eta,
 net_revenue,contribution,payouts,incentives,processing,other_costs,elapsed_minutes,is_synthetic
 from mart.public_requests order by request_id""",
    "workforce": "select zone,day,online,busy,earnings,is_synthetic from mart.workforce order by zone,day",
    "mart_stockouts": "select store as zone, (observed at time zone 'Asia/Kolkata')::date as day,is_synthetic from mart.mart_stockouts order by 1,2",
    "mart_holds": "select * from mart.mart_holds order by zone,booking_date",
    "mart_zone_hour": """select zone,service,local_time::date as day,to_char(local_time,'HH24:00') as hour,
 to_char(local_time,'ID Dy') as weekday,jobs,missing_feed,is_synthetic
 from (select *,h at time zone 'Asia/Kolkata' local_time from mart.mart_zone_hour) z order by h,zone,service""",
    "demand": "select zone,service,target at time zone 'Asia/Kolkata' target,value,is_synthetic from mart.demand order by target,zone,service",
    "staffing": "select zone,target at time zone 'Asia/Kolkata' target,needed,scheduled,gap,is_synthetic from mart.staffing order by target,zone",
    "customer_groups": "select * from mart.customer_groups order by metric,cohort_month,services,elapsed_week",
    "risk_groups": "select *,case when high_risk then 'Highest decile' else 'Remaining customers' end as band from mart.risk_groups order by target,band",
    "baseline": "select * from mart.baseline order by zone,period",
    "refresh": "select * from mart.refresh",
}


def kind(name, values):
    if name in {
        "contribution",
        "net_revenue",
        "payouts",
        "incentives",
        "processing",
        "other_costs",
        "earnings",
    }:
        return "decimal"
    if name in {
        "booking_date",
        "cohort_month",
        "day",
        "changed",
        "eta",
        "promise",
        "finished",
        "target",
        "cutoff",
        "published_at",
    }:
        return "dateTime"
    first = next((v for v in values if v is not None), None)
    return {
        str: "string",
        int: "int64",
        date: "dateTime",
        datetime: "dateTime",
        bool: "boolean",
        Decimal: "double",
        float: "double",
        type(None): "string",
    }[type(first)]


def encode(v):
    if isinstance(v, datetime):
        return v.replace(tzinfo=None).isoformat()
    if isinstance(v, date):
        return v.isoformat() + "T00:00:00"
    if isinstance(v, Decimal):
        return str(v)
    return v


def table(name, rows):
    keys = list(rows[0])
    columns = []
    conversions = []
    for key in keys:
        data = kind(key, (row[key] for row in rows))
        col = dict(name=key, dataType=data, sourceColumn=key, summarizeBy="none")
        if data == "dateTime":
            col["formatString"] = (
                "dd MMM yyyy HH:mm"
                if key not in ("day", "booking_date", "cohort_month")
                else "dd MMM yyyy"
            )
        if data == "decimal":
            col["formatString"] = MONEY
        if key == "is_synthetic":
            col["isHidden"] = True
        columns.append(col)
        conversions.append('{"' + key + '", ' + TYPES[data] + "}")
    matrix = [[encode(row[k]) for k in keys] for row in rows]
    raw = json.dumps(matrix, separators=(",", ":")).encode()
    blob = base64.b64encode(zlib.compress(raw, 9, wbits=-15)).decode()
    chunks = ",\n".join(
        '    "' + blob[i : i + 16000] + '"' for i in range(0, len(blob), 16000)
    )
    expr = [
        "let",
        "    Data = Text.Combine({",
        *chunks.splitlines(),
        "    }),",
        "    Rows = Json.Document(Binary.Decompress(Binary.FromText(Data, BinaryEncoding.Base64), Compression.Deflate)),",
        "    T = Table.FromRows(Rows, {" + ", ".join(map(json.dumps, keys)) + "}),",
        "    Typed = Table.TransformColumnTypes(T, {"
        + ", ".join(conversions)
        + '}, "en-US")',
        "in",
        "    Typed",
    ]
    return dict(
        name=name,
        columns=columns,
        partitions=[
            dict(name=name, mode="import", source=dict(type="m", expression=expr))
        ],
    )


def snapshot(db):
    db.execute("set transaction isolation level repeatable read, read only")
    db.execute("set local role cityflow_report")
    result = {}
    for name, sql in SOURCES.items():
        cur = db.execute(sql)
        names = [col.name for col in cur.description]
        result[name] = [{"city": "pilot", **dict(zip(names, row))} for row in cur]
        if not result[name] or any(
            r["is_synthetic"] is not True or r.get("city", "pilot") != "pilot"
            for r in result[name]
        ):
            raise ValueError(name)
    return result


def build(data):
    tables = {name: table(name, rows) for name, rows in data.items()}
    rel = []
    dims = {
        "City": "city",
        "Zone": "zone",
        "Service": "service",
        "BookingDate": "booking_date",
        "CohortDate": "cohort_month",
        "TargetTime": "target",
    }
    for dim, key in dims.items():
        values = set()
        for name, rows in data.items():
            if dim == "TargetTime" and name == "risk_groups":
                continue
            field = "day" if key == "booking_date" and "day" in rows[0] else key
            if field not in rows[0]:
                continue
            values.update(r[field] for r in rows)
            rel.append(
                dict(
                    name=f"{name}_{dim}",
                    fromTable=name,
                    fromColumn=field,
                    toTable=dim,
                    toColumn=key,
                    crossFilteringBehavior="oneDirection",
                )
            )
        dimrows = []
        for v in sorted(values):
            item = {key: v, "is_synthetic": True}
            if dim == "BookingDate":
                item["Month"] = v.strftime("%Y-%m")
            if dim == "TargetTime":
                item["Hour"] = v.strftime("%H:%M")
            dimrows.append(item)
        tables[dim] = table(dim, dimrows)
    tables["Bridge"] = table(
        "Bridge",
        [
            dict(Step=label, is_synthetic=True)
            for label in [
                "1 Revenue",
                "2 Payouts",
                "3 Incentives",
                "4 Processing",
                "5 Other costs",
            ]
        ],
    )
    measures = []
    for line in (BI / "measures.dax").read_text(encoding="utf-8").splitlines() + (
        BI / "project_extras.dax"
    ).read_text(encoding="utf-8").splitlines():
        key, expr = line.split(" = ", 1)
        fmt = "#,0"
        if "%" in key or key in ["Utilization", "Repeat 30d"]:
            fmt = "0.00%"
        if key in [
            "Net Revenue",
            "Contribution",
            "Contribution per Request",
            "Hourly Earnings",
            "Cost change",
            "Payouts INR",
            "Processing INR",
        ]:
            fmt = MONEY
        if key in ["Data Cutoff", "Published At"]:
            fmt = "dd MMM yyyy HH:mm"
        if key in ["Snapshot", "Job shading", "Retention shading"]:
            measures.append(dict(name=key, expression=expr))
            continue
        measures.append(dict(name=key, expression=expr, formatString=fmt))
    tables["refresh"]["measures"] = measures
    return dict(
        name="CityFlow",
        compatibilityLevel=1600,
        model=dict(
            culture="en-US",
            sourceQueryCulture="en-US",
            defaultPowerBIDataSourceVersion="powerBI_V3",
            tables=list(tables.values()),
            relationships=rel,
            annotations=[dict(name="__PBI_TimeIntelligenceEnabled", value="0")],
        ),
    )


if __name__ == "__main__":
    with connect() as db:
        data = snapshot(db)
    model = build(data)
    (MODEL / "model.bim").write_text(
        json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(len(model["model"]["tables"]), len(model["model"]["relationships"]))
