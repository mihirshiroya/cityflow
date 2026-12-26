import pytest
from cityflow.db import connect, initialize
from cityflow.run_pipeline import run, LOCK


def test_broken_batch(capsys, monkeypatch):
    monkeypatch.setenv("CITYFLOW_ALERT_URL", "")
    with connect() as db:
        initialize(db)
        db.commit()
        before = db.execute("select 'mart'::regnamespace::oid").fetchone()
        with pytest.raises(ValueError):
            run({"event": [{"is_synthetic": False}]}, "negative-test")
        assert "ALERT" in capsys.readouterr().err
        assert db.execute("select 'mart'::regnamespace::oid").fetchone() == before
        assert db.execute(
            "select status from ops.pipeline_run order by id desc limit 1"
        ).fetchone() == ("failed",)
        db.execute("select pg_advisory_xact_lock(%s)", (LOCK,))
        with pytest.raises(RuntimeError, match="already running"):
            run()
