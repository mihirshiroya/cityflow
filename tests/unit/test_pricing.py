from decimal import Decimal as D
from cityflow.pricing import simulate


def test_simulation():
    for service, stale, supply, price in [
        ("bike", False, 1, "22"),
        ("bike", True, 1, "20"),
        ("bike", False, 0, "20"),
        ("pharmacy", False, 1, "20"),
    ]:
        value, flag = simulate(service, D("10"), D("2"), D("5"), True, supply, stale)
        assert value == D(price) and flag == bool(stale or not supply)
