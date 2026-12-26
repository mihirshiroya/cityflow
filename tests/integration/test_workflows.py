import yaml
from cityflow.validate import rebuild
from cityflow.config import ROOT

rules = yaml.safe_load((ROOT / "tests/golden/expected.yml").read_text())


def run(service, extra=()):
    events = []
    for i, name in enumerate([*rules["workflows"][service], *extra]):
        events.append(
            dict(
                event_id=str(i),
                source="fixture",
                event_type=name,
                service=service,
                event_time_utc=f"2025-01-01T00:{i:02d}:00Z",
                rider_id=str(i),
                payload=(
                    {
                        "window_end": "2025-01-01T00:01:00Z",
                        "window_start": "2025-01-01T00:00:00Z",
                        "approval_required": True,
                    }
                    if not i
                    else {}
                ),
            )
        )
    return rebuild(events[::-1])


def test_r1():
    s, bad = run("bike")
    assert not bad and s["attempts"] == 2 and s["rider"] == "3"


def test_r2():
    assert run("grocery")[0]["status"] == "cancelled"


def test_r3():
    s, bad = run("pharmacy", ["picked_up"])
    assert s["status"] == "failed" and len(bad) == 1


def test_r4():
    s, bad = run("courier")
    assert not bad and s["missed_window"] and s["status"] == "completed"


def test_r6():
    s, bad = run("bike", ["driver_assigned"])
    assert len(bad) == 1 and s["status"] == "completed"
