import numpy as np
import pandas as pd
import pytest

from energytracker import climatology, correction


def test_normals_shape_and_seasonality():
    n = climatology.load_normals()
    assert n.index.min() == 1 and n.index.max() == 366 and "national" in n.columns
    assert not n["national"].isna().any()
    jan, jul = n.loc[15, "national"], n.loc[196, "national"]
    assert jan > 20 and jul < 1
    assert climatology.window_normal("2026-12-12", "2026-12-17") == pytest.approx(
        n.loc[346:351, "national"].sum())


def _frame(bias_by_lead):
    rows = []
    for init in pd.date_range("2026-11-01", periods=6, freq="D"):
        for lead in (1, 2, 3):
            valid = init + pd.Timedelta(days=lead - 1)
            for member, spread in enumerate((-1.0, 1.0)):
                rows.append({"init": init, "valid_date": valid, "member": member,
                             "hdd": 10.0 + bias_by_lead[lead] + spread})
    return pd.DataFrame(rows)


def test_lead_bias_recovers_offsets_and_apply_removes_them():
    truth = {1: 0.5, 2: 1.0, 3: -0.25}
    frame = _frame(truth)
    obs_hdd = pd.Series(10.0, index=pd.date_range("2026-11-01", periods=10, freq="D"))
    bias = correction.lead_bias(frame, obs_hdd)
    assert bias.to_dict() == pytest.approx(truth)
    fixed = correction.apply(frame, bias)
    assert list(fixed.columns) == list(frame.columns)
    assert np.allclose(fixed.groupby(["init", "valid_date"])["hdd"].mean(), 10.0)
    assert np.allclose(correction.lead_bias(fixed, obs_hdd), 0.0)


def test_apply_floors_at_zero_and_ignores_unknown_leads():
    frame = pd.DataFrame({"init": pd.to_datetime(["2026-11-01", "2026-11-01"]),
                          "valid_date": pd.to_datetime(["2026-11-01", "2026-11-05"]),
                          "member": [0, 0], "hdd": [0.2, 3.0]})
    out = correction.apply(frame, pd.Series({1: 1.0}))
    assert out["hdd"].tolist() == [0.0, 3.0]
