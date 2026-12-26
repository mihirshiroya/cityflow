from uuid import uuid4
import pytest
from cityflow.db import connect, initialize
from cityflow.ingest import land, process
from cityflow.simulator import generate


def test_replay():
    with connect() as db:
        initialize(db)
        source = uuid4().hex
        e = dict(generate(days=1)["event"][0], source=source, request_id=source)
        batch = {"event": [e, e, dict(e, payload={}), {}]}
        land(db, source, source, batch)
        land(db, source, source, batch)
        with pytest.raises(RuntimeError), db.transaction():
            process(db, source, lambda *_: (_ for _ in ()).throw(RuntimeError()))
        assert not db.execute(
            "select * from ops.checkpoint where source=%s", (source,)
        ).fetchone()
        for _ in range(2):
            process(db, source, lambda *_: None)
        assert db.execute(
            "select count(*) from staging.events where source=%s", (source,)
        ).fetchone() == (1,)
        assert db.execute(
            "select count(*) from ops.exception_queue where source_ref like %s",
            (source + "%",),
        ).fetchone() == (2,)
        db.rollback()
