"""Check the actual portable model, including the embedded Power Query inputs."""

import json
import base64
import zlib
from decimal import Decimal
from cityflow.config import ROOT

PROJECT = ROOT / "powerbi/project"
MODEL = json.loads(
    (PROJECT / "CityFlow.SemanticModel/model.bim").read_text(encoding="utf-8")
)["model"]
TABLES = {t["name"]: t for t in MODEL["tables"]}


def unpack(table):
    lines = table["partitions"][0]["source"]["expression"]
    encoded = "".join(
        json.loads(s.strip().rstrip(",")) for s in lines if s.strip().startswith('"')
    )
    rows = json.loads(zlib.decompress(base64.b64decode(encoded), -15))
    columns = [c["name"] for c in table["columns"]]
    return [dict(zip(columns, row, strict=True)) for row in rows]


def test_snapshot():
    data = {key: unpack(t) for key, t in TABLES.items()}
    for rows in data.values():
        assert rows and all(row["is_synthetic"] for row in rows)
        assert not {"customer_id", "rider_id", "reason", "payload"} & rows[0].keys()
    for r in MODEL["relationships"]:
        dim = [row[r["toColumn"]] for row in data[r["toTable"]]]
        assert len(set(dim)) == len(dim)
        assert {row[r["fromColumn"]] for row in data[r["fromTable"]]} <= set(dim)
    jobs = data["mart_request"]
    assert len(jobs) == len({r["request_id"] for r in jobs}) == 6745
    assert sum(Decimal(r["contribution"]) for r in jobs) == Decimal("43835.00")
    assert sum(r["jobs"] for r in data["mart_zone_hour"]) == len(jobs)
    assert len(data["demand"]) == 480 and len(data["staffing"]) == 120
    assert all(
        row["customers"] >= 10
        for k in ["risk_groups", "customer_groups"]
        for row in data[k]
    )


def test_no_name_collisions():
    for table in TABLES.values():
        cols = {c["name"].casefold() for c in table["columns"]}
        assert not cols.intersection(
            m["name"].casefold() for m in table.get("measures", [])
        )
