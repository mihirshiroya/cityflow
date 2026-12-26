from cityflow.validate import rebuild
from cityflow.simulator import generate


def test_impossible():
    first = generate(days=1)["event"][0]
    state, bad = rebuild([first, first | dict(event_type="completed", event_id="zz")])
    assert state["status"] == "submitted" and len(bad) == 1
