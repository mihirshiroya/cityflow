from decimal import Decimal as D, ROUND_HALF_UP
from cityflow.config import load_settings


def simulate(service, fee, rate, km, shortage, supply, stale):
    base = fee + rate * km
    flag = bool(stale or not supply)
    multiplier = (
        min(load_settings().price_cap_multiplier, D("1.10"))
        if service == "bike" and shortage and not flag
        else D(1)
    )
    return (base * multiplier).quantize(D(".01"), rounding=ROUND_HALF_UP), flag
