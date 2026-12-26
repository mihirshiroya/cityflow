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


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_project_and_bindings():
    report = PROJECT / read(PROJECT / "CityFlow.pbip")["artifacts"][0]["report"]["path"]
    model_path = read(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    assert (report / model_path / "model.bim").is_file()
    pages = report / "definition/pages"
    meta = read(pages / "pages.json")
    assert meta["activePageName"] == meta["pageOrder"][0]
    assert set(meta["pageOrder"]) == {p.name for p in pages.iterdir() if p.is_dir()}
    for folder in meta["pageOrder"]:
        page = read(pages / folder / "page.json")
        boxes = []
        for path in (pages / folder / "visuals").glob("*/visual.json"):
            obj = read(path)
            assert path.parent.name == obj["name"]
            point = obj["position"]
            left, top = point["x"], point["y"]
            right, bottom = left + point["width"], top + point["height"]
            assert (
                0 <= left < right <= page["width"]
                and 0 <= top < bottom <= page["height"]
            )
            for x, y, r, b in boxes:
                assert right <= x or left >= r or bottom <= y or top >= b
            boxes.append((left, top, right, bottom))
            for role in obj["visual"].get("query", {}).get("queryState", {}).values():
                for p in role["projections"]:
                    kind, expr = next(iter(p["field"].items()))
                    table = TABLES[expr["Expression"]["SourceRef"]["Entity"]]
                    assert expr["Property"] in [
                        item["name"] for item in table[kind.lower() + "s"]
                    ]
        assert len(boxes) >= 10


def test_extracted_project(tmp_path):
    from zipfile import ZipFile

    with ZipFile(PROJECT.parent / "CityFlow-PBIP.zip") as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert not name.startswith("/") and not any(
                part.startswith(".") for part in name.split("/")
            )
            assert archive.read(name) == (PROJECT / name).read_bytes().replace(
                b"\r\n", b"\n"
            )
        archive.extractall(tmp_path)
    report = (
        tmp_path / read(tmp_path / "CityFlow.pbip")["artifacts"][0]["report"]["path"]
    )
    model = (
        report / read(report / "definition.pbir")["datasetReference"]["byPath"]["path"]
    )
    assert read(model / "model.bim")["model"] == MODEL
    pages = report / "definition/pages"
    names = read(pages / "pages.json")["pageOrder"]
    assert [read(pages / name / "page.json")["displayName"] for name in names] == [
        "Business performance",
        "Operations",
        "Customers",
        "Geographic demand",
    ]
    for path in PROJECT.rglob("*"):
        if path.is_file() and ".pbi" not in path.parts:
            assert (tmp_path / path.relative_to(PROJECT)).is_file()
