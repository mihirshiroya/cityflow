from jinja2 import Template
from cityflow.config import ROOT, load_settings
from cityflow.db import connect


def test_midnight():
    model = Template((ROOT / "dbt/models/core/rider_hour.sql").read_text())
    sql = model.render(
        ref=lambda _: "sample", env_var=lambda *_: load_settings().timezone
    )
    with connect() as db:
        result = db.execute(
            """with sample(rider_id,zone,state,eligible,is_synthetic,starts,ends) as
  (values('r','z','busy','[]',true,'2025-01-01 23:40+05:30'::timestamptz,'2025-01-02 00:30+05:30'::timestamptz))
  select minutes from (""" + sql + ") t order by h"
        ).fetchall()
        assert result == [(20,), (30,)]
