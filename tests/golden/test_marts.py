from jinja2 import Template
from cityflow.db import connect
from cityflow.config import ROOT


def model(name):
    return Template((ROOT / f"dbt/models/mart/{name}.sql").read_text()).render(
        ref=lambda t: t
    )


def test_extra_line():
    with connect() as db:
        db.execute(
            "create temp table fact_request as select 'a' request_id, now() booked, now() finished"
        )
        db.execute(
            "create temp table fact_ledger as select 'a' request_id,'fee' category,10::numeric amount"
        )
        db.execute("create temp table fact_line(request_id text,line_id int)")
        for i in (1, 2):
            db.execute("insert into fact_line values('a',%s)", (i,))
            assert db.execute(
                "select count(*),sum(contribution) from ("
                + model("mart_request")
                + ") m"
            ).fetchone() == (1, 10)
