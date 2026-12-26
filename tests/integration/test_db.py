from cityflow.db import connect


def test_warehouse():
    with connect() as db:
        assert db.info.server_version // 10000 == 16
        assert db.execute("SHOW TIME ZONE").fetchone() == ("UTC",)
