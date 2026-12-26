from contextlib import contextmanager
import pytest
from cityflow.db import connect, initialize
from cityflow.run_pipeline import run, LOCK


def test_broken_batch(capsys, monkeypatch):
    monkeypatch.setenv("CITYFLOW_ALERT_URL", "")
    with connect() as db:
        initialize(db)
        db.commit()
        before = db.execute("select 'mart'::regnamespace::oid").fetchone()

        @contextmanager
        def isolated_log():
            with connect() as test_db:
                try:
                    yield test_db
                finally:
                    # Only remove this session's deliberate failed run, never a worker's.
                    row = test_db.execute("""
                        delete from ops.pipeline_run
                        where id=currval(pg_get_serial_sequence('ops.pipeline_run','id'))
                        and status='failed' and detail='ValueError' returning status
                    """).fetchone()
                    assert row == ("failed",)

        with monkeypatch.context() as context:
            context.setattr("cityflow.run_pipeline.connect", isolated_log)
            with pytest.raises(ValueError):
                run({"event": [{"is_synthetic": False}]}, "negative-test")
        assert "ALERT" in capsys.readouterr().err
        assert db.execute("select 'mart'::regnamespace::oid").fetchone() == before
        db.execute("select pg_advisory_xact_lock(%s)", (LOCK,))
        with pytest.raises(RuntimeError, match="already running"):
            run()
