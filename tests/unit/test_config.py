from decimal import Decimal
import pytest
from cityflow.config import load_settings


def test_defaults():
    settings = load_settings()
    assert settings.timezone == "Asia/Kolkata"
    assert settings.target_utilization == Decimal("0.80")
    assert settings.power_bi_capacity is None


@pytest.mark.parametrize(
    "bad", ["timezone: Mars", "target_utilization: 2", "unknown: true"]
)
def test_invalid(tmp_path, bad):
    from cityflow.config import DEFAULT_PATH

    path = tmp_path / "bad.yml"
    key = bad.split(":")[0]
    lines = DEFAULT_PATH.read_text().splitlines()
    path.write_text(
        "\n".join([line for line in lines if not line.startswith(key + ":")] + [bad])
    )
    with pytest.raises(ValueError):
        load_settings(path)
