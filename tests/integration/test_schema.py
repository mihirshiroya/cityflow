import pytest
import psycopg
from cityflow.db import connect, initialize


def test_schema():
    with connect() as db:
        initialize(db)
        initialize(db)
        assert db.execute(
            "select count(*) from information_schema.schemata where schema_name in ('raw','staging','core','mart','ops','ml')"
        ).fetchone() == (6,)
        for action in [
            "update raw.event set payload=payload",
            "delete from raw.event",
            "truncate raw.event",
        ]:
            with pytest.raises(psycopg.errors.RaiseException), db.transaction():
                db.execute(action)
