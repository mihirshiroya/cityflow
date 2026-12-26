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


def test_worked_example():
    import yaml
    from decimal import Decimal

    f = yaml.safe_load((ROOT / "tests/golden/expected.yml").read_text())
    with connect() as db:
        db.execute(
            """create temp table fact_request as
   select i::text request_id, current_date booking_date,'bike' service,'z' zone,
   now() booked,now()+make_interval(mins=>%s) promise,
   now()+make_interval(mins=>m) finished,s status
   from unnest(%s::text[],%s::int[]) with ordinality u(s,m,i)""",
            (f["promise"], f["outcomes"], f["minutes"]),
        )
        db.execute(
            "create temp table fact_ledger(request_id text,category text,amount numeric(12,2))"
        )
        for category, amount in f["postings"]:
            db.execute(
                "insert into fact_ledger values(%s,%s,%s)",
                ("10" if category == "processing" else "1", category, amount),
            )
        db.execute("create temp table mart_request as " + model("mart_request"))
        assert db.execute(
            "select on_time,cancellation,net_revenue,contribution,margin,per_request from ("
            + model("kpis")
            + ") k"
        ).fetchone() == tuple(map(Decimal, f["expected"]))
