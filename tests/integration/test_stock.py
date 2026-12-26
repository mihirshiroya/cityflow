from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from cityflow.db import connect, initialize
from cityflow.simulator import reserve, release, dispatch, generate
import pytest


def test_last_unit():
    sku = uuid4().hex
    with connect() as db:
        initialize(db)
        db.execute("insert into ops.stock values (%s,1)", (sku,))
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda i: reserve(sku, str(i) + sku, 1), range(2)))
    assert sum(results) == 1
    key = str(results.index(True)) + sku
    assert release(key) and not release(key)


def test_sim():
    with pytest.raises(ValueError):
        dispatch(True, False)
    assert generate(7, 3) == generate(7, 3)
    assert (
        len(
            {
                e["payload"]["pickup_zone"]
                for e in generate(7, 3)["event"]
                if e["event_type"] == "submitted"
            }
        )
        == 5
    )
