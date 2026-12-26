import pandas as pd
from cityflow.ml.forecast import demand_features, backlog


def test_future_changes():
    t = pd.date_range("2025-01-01", periods=200, freq="h", tz="UTC")
    df = pd.DataFrame(dict(h=t, zone="a", service="bike", jobs=1))
    orig = demand_features(df)
    df.loc[176:, "jobs"] = 200
    assert demand_features(df)[["lag24", "lag168"]].equals(orig[["lag24", "lag168"]])
    assert (
        backlog(t[:3], t[3:6]).tolist() == backlog(t[:3], t[6:9]).tolist() == [0, 1, 2]
    )
