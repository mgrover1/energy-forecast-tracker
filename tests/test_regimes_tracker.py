import numpy as np
import pandas as pd

from energytracker import fields, regimes, tracker
from energytracker import postprocess as pp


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
    assert model.n_regimes == 6
    assert departures == sorted(departures, reverse=True)
    assert len(set(model.names)) == model.n_regimes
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


def test_cold_share_counts_only_colder_than_normal_regimes():
    meta = regimes.load_default().extra["meta"]
    n_cold = sum(m["hdd_departure"] > 0 for m in meta)
    shares = np.zeros(len(meta) + 1)
    shares[0], shares[-2] = 0.3, 0.7
    assert 0 < n_cold < len(meta)
    assert np.isclose(tracker.cold_share(shares), 0.3)


def _table(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    truth = rng.normal(0, 4, n)
    return pd.DataFrame({"lead": np.tile(np.arange(1, 5), n // 4), "obs": truth,
                         "good": truth + rng.normal(0, 1, n) + 1.0, "noise": rng.normal(0, 4, n)})


def test_blend_prefers_the_skilful_model_and_removes_bias():
    t = _table()
    coef = pp.fit(t, ["good", "noise"])
    assert all(c["weights"]["good"] > 0.8 and c["weights"]["noise"] < 0.1 for c in coef.values())
    pred = pp.predict(t, coef, ["good", "noise"])
    assert abs(float((pred - t["obs"]).mean())) < 0.05


def test_shrinkage_pulls_a_noise_forecast_to_the_normal():
    t = _table()
    coef = pp.fit(t, ["noise"])
    assert all(c["weights"]["noise"] < 0.15 for c in coef.values())
    shrunk = pp.mae_by_lead(pp.predict(t, coef, ["noise"]), t).mean()
    plain = pp.mae_by_lead(pp.debias(t, t, "noise"), t).mean()
    assert shrunk < 0.8 * plain
