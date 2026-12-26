from datetime import timedelta
import pandas as pd
from cityflow.ml.decisions import snapshot


def test_labels():
    t = pd.Timestamp("2025-03-05", tz="UTC")
    d = pd.DataFrame(
        dict(
            customer_id=["a", "a", "b", "c"],
            finished=[t - timedelta(days=i) for i in [5, -30, 60, 61]],
            spend=[1, 2, 3, 4],
        )
    )
    s = snapshot(d, t)
    assert s.inactive.to_dict() == {"a": 0, "b": 1}
    assert s.loc["a", "spend"] == 1
