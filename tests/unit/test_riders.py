from cityflow.ml.decisions import capacity


def test_shared():
    assert capacity({"bike": 480}, []) == (10, 10)
    assert capacity({"bike": 48, "courier": 48}, [{"bike"}, {"bike"}]) == (2, 1)
    assert capacity({"bike": 24, "courier": 24}, [{"bike", "courier"}]) == (1, 0)
