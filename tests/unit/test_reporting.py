from cityflow.config import ROOT
from runpy import run_path
import re


def test_measure_installation():
    files = ROOT / "powerbi"
    query = run_path(str(ROOT / "scripts/bi_evidence.py"))["measure_query"]()
    assert query == (files / "install.dax").read_text()
    names = re.findall(r"MEASURE 'mart_request'\[([^\]]+)\]", query)
    assert len(names) == len(set(names)) >= 25
    assert "cohorts[" not in query
    assert "mart.mart_request" not in (files / "compare.sql").read_text()


def test_reporting_access_list():
    connection = (ROOT / "powerbi/connection.pq").read_text()
    tables = set(re.findall('"([a-z_]+)"', connection.split("Source =")[0]))
    check = (ROOT / "sql/check_access.sql").read_text()
    reported = set(
        re.findall(
            "'([a-z_]+)'",
            check.split("foreach t in array array[")[1].split("] loop")[0],
        )
    )
    assert tables == reported and len(tables) == 12
