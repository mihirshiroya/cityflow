import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.loads(Path("docs/contracts/event.schema.json").read_text())
validator = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
instant = "2026-01-01T00:00:00Z"
event = dict(
    event_id="e1",
    request_id="r1",
    source="simulator",
    service="bike",
    event_type="submitted",
    event_time_utc=instant,
    source_updated_at=instant,
    ingested_at=instant,
    is_synthetic=True,
    payload={},
)


def test_event_contract():
    Draft202012Validator.check_schema(SCHEMA)
    validator.validate(event)
    for key in event:
        assert not validator.is_valid({k: v for k, v in event.items() if k != key})


@pytest.mark.parametrize(
    "change",
    [
        {"event_time_utc": "2026-02-30T00:00:00Z"},
        {"source_updated_at": "2026-01-01"},
        {"ingested_at": "2026-01-01T03:00:00+03:00"},
        {"request_id": ""},
        {"service": "taxi"},
        {"event_type": "review_approved"},
        {"phone": "invalid"},
        {"payload": {"prescription": "invalid"}},
        {"is_synthetic": False},
    ],
)
def test_invalid_envelope(change):
    assert not validator.is_valid(event | change)


@pytest.mark.parametrize(
    "service,transition",
    [
        ("bike", "driver_unassigned"),
        ("pharmacy", "review_rejected"),
        ("grocery", "stock_reserved"),
        ("courier", "handoff_retried"),
    ],
)
def test_service_vocabulary(service, transition):
    validator.validate(event | dict(service=service, event_type=transition))
