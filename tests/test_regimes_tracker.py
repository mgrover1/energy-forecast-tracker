import numpy as np
import pandas as pd

from energytracker import fields, regimes, tracker


def test_window_is_forecast_days_4_to_9():
    w = tracker.window_dates("2026-12-09")
    assert len(w) == 6
    assert w[0] == pd.Timestamp("2026-12-12") and w[-1] == pd.Timestamp("2026-12-17")


def test_valid_dates_start_one_day_after_init():
    v = fields.valid_dates(pd.Timestamp("2026-12-09"))
    assert len(v) == fields.N_DAYS
    assert v[0] == pd.Timestamp("2026-12-10")


def test_default_regimes_ordered_coldest_first():
    model = regimes.load_default()
    departures = [m["hdd_departure"] for m in model.extra["meta"]]
    assert model.n_regimes == 4
    assert departures == sorted(departures, reverse=True)
    assert abs(sum(m["frequency"] for m in model.extra["meta"]) - 0.95) < 0.02


def test_composite_field_is_assigned_to_its_own_regime():
    model = regimes.load_default()
    extra = model.extra
    date = pd.Timestamp("2026-01-15")
    clim = extra["clim"][date.dayofyear - 1].astype(float)
    for k in range(model.n_regimes):
        z = (clim + extra["composites"][k])[None, None]  # (day, member, lat, lon)
        labels = regimes.assign_forecast(z, pd.DatetimeIndex([date]), extra["lat"], extra["lon"])
        assert labels.shape == (1, 1)
        assert labels[0, 0] == k


def test_shares_sum_to_one():
    s = regimes.shares(np.array([0, 0, 1, regimes.UNASSIGNED]), 4)
    assert np.isclose(s.sum(), 1.0)
    assert s[0] == 0.5 and s[-1] == 0.25
