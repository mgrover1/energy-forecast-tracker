import numpy as np
import pandas as pd
import pytest
import xarray as xr

from energytracker import brief, hindcast, regimes, revisions, signals, storage, verify
from energytracker import degree_days as hdd
from energytracker.cli import demo_brief


def test_hdd_and_cdd():
    assert hdd.hdd(np.array([70.0, 65.0, 40.0])).tolist() == [0.0, 0.0, 25.0]
    assert hdd.cdd(np.array([70.0, 65.0, 40.0])).tolist() == [5.0, 0.0, 0.0]
    assert hdd.kelvin_to_f(273.15) == pytest.approx(32.0)


def test_gas_day_label_starts_at_15z():
    t = pd.DatetimeIndex(["2026-12-08 14:00", "2026-12-08 15:00"])
    labels = hdd.day_label(t, gas_day=True)
    assert labels[0] == pd.Timestamp("2026-12-07")
    assert labels[1] == pd.Timestamp("2026-12-08")


def test_daily_mean_minmax_vs_mean():
    time = pd.date_range("2026-12-08", periods=4, freq="6h")
    t = xr.DataArray([30.0, 30.0, 30.0, 50.0], dims="time", coords={"time": time})
    assert float(hdd.daily_mean(t, "minmax")[0]) == 40.0
    assert float(hdd.daily_mean(t, "mean")[0]) == 35.0


def test_weighted_index_and_leverage():
    dd = xr.DataArray([10.0, 30.0], dims="point")
    w = xr.DataArray([1.0, 3.0], dims="point")
    assert float(hdd.weighted_index(dd, w)) == 25.0
    lev = hdd.regional_leverage(xr.DataArray([70.0, 40.0], dims="point"), w)
    assert lev.values.tolist() == [0.0, 0.75]


def test_window_total_needs_full_coverage():
    days = pd.date_range("2026-12-08", periods=4)
    table = pd.DataFrame([[1.0, 2.0, 3.0, 4.0], [1.0, 2.0, np.nan, 4.0]], columns=days)
    totals = revisions.window_total(table, days[1], days[3])
    assert totals.iloc[0] == 9.0
    assert np.isnan(totals.iloc[1])


def test_streak_and_week2_share():
    assert revisions.same_sign_streak([-2, 5, 4, 3, 5]) == 4
    assert revisions.same_sign_streak([1, -1]) == 1
    assert revisions.same_sign_streak([]) == 0
    delta = [0.0] * 7 + [1.0] * 8
    assert revisions.week2_share(delta) == 1.0


def test_timing_vs_airmass_pure_shift_and_pure_offset():
    prev = np.array([20, 20, 30, 40, 30, 20, 20, 20], dtype=float)
    earlier = np.array([20, 30, 40, 30, 20, 20, 20, 20], dtype=float)
    out = revisions.timing_vs_airmass(prev, earlier)
    assert out["shift_days"] == -1
    assert out["airmass"] == pytest.approx(0.0)

    out = revisions.timing_vs_airmass(prev, prev + 2.0)
    assert out["shift_days"] == 0
    assert out["timing"] == 0.0
    assert out["airmass"] == pytest.approx(16.0)
    assert out["airmass_share"] == 1.0


def test_crps_matches_brute_force_and_degenerate_case():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(5, 21))
    y = rng.normal(size=5)
    brute = np.abs(x - y[:, None]).mean(1) - 0.5 * np.abs(x[:, :, None] - x[:, None, :]).mean((1, 2))
    assert np.allclose(verify.crps_ensemble(x, y), brute)
    assert verify.crps_ensemble(np.full(10, 3.0), 5.0) == pytest.approx(2.0)


def test_spread_skill_near_one_for_reliable_ensemble():
    rng = np.random.default_rng(1)
    truth_mean = rng.normal(size=4000)
    obs = truth_mean + rng.normal(size=4000)
    members = truth_mean[:, None] + rng.normal(size=(4000, 30))
    assert verify.spread_skill(members, obs) == pytest.approx(1.0, abs=0.08)
    assert abs(verify.bias(members, obs)) < 0.1


def test_regimes_recover_separated_clusters_and_flag_outliers():
    rng = np.random.default_rng(2)
    centres = np.array([[8.0] * 6, [-8.0] * 6, [8.0, -8.0] * 3])
    train = np.vstack([c + rng.normal(scale=0.5, size=(200, 6)) for c in centres])
    model = regimes.fit(train, n_eofs=3, n_regimes=3)
    labels = regimes.assign(model, centres)
    assert len(set(labels.tolist())) == 3 and regimes.UNASSIGNED not in labels
    assert regimes.assign(model, np.full((1, 6), 500.0))[0] == regimes.UNASSIGNED
    sh = regimes.shares(np.array([0, 0, 1, regimes.UNASSIGNED]), 3)
    assert sh.tolist() == [0.5, 0.25, 0.0, 0.25]
    assert regimes.hdd_per_point_shift([428, 386, 400], 1, 0) == pytest.approx(4.2)


def _sample_signals():
    return signals.evaluate(streak=4, revision=11.0, typical_change=7.0,
                            model_revisions=[11.0, 9.0, -3.0], regime_change_pts=7.0,
                            week2_share=0.73, airmass_share=0.73)


def test_signals_flags_and_confidence():
    sig = {s.name: s for s in _sample_signals()}
    assert [s.fired for s in sig.values()] == [True, True, True, False, True, True]
    assert sig["agreement"].value == 2
    assert sig["size"].value == pytest.approx(11 / 7)
    assert signals.confidence(list(sig.values())) == "medium"


def test_brief_text_and_quiet_day():
    text = brief.render(init_label="X", total=412, revision=11, vs_consensus=6, vs_normal=38,
                        where="week 2", signals=_sample_signals(), next_run="12Z")
    assert "Call: colder. Confidence: medium." in text
    assert "- 15-day: 412 HDD." in text
    assert "Signals: 5 of 6." in text and "regime shift" in text
    quiet = signals.evaluate(streak=1, revision=1.0, typical_change=7.0, model_revisions=[1.0, -1.0],
                             regime_change_pts=0.0, week2_share=0.2, airmass_share=0.2)
    assert "No change worth acting on" in brief.render(
        init_label="X", total=400, revision=1, vs_consensus=None, vs_normal=0,
        where="-", signals=quiet, next_run="12Z")
    assert "SYNTHETIC" in demo_brief()


def test_storage_weeks_end_on_friday():
    # 2026-12-04 is a Friday. Gas days Fri 4 Dec .. Thu 10 Dec belong to the week ending Fri 11 Dec.
    days = pd.date_range("2026-12-04", "2026-12-12")
    s = pd.Series(1.0, index=days)
    weeks = storage.storage_week_sums(s)
    assert weeks.index.tolist() == [pd.Timestamp("2026-12-11")]
    assert weeks.iloc[0] == 7.0


def test_storage_fit_recovers_slope():
    h = pd.Series(np.arange(100.0, 200.0, 10.0))
    bcf = -20.0 - 0.9 * h
    fit = storage.fit_linear(h, bcf)
    assert fit["slope_bcf_per_hdd"] == pytest.approx(-0.9)
    assert storage.predict(fit, 150.0) == pytest.approx(-155.0)


def test_hindcast_score():
    events = pd.DataFrame({
        "n_fired": [5, 5, 1, 1],
        "revision": [10.0, 10.0, 10.0, -10.0],
        # observed minus new forecast
        "verified_error": [2.0, -30.0, -30.0, 30.0],
        "persistence": [True, True, False, False],
    })
    out = hindcast.score(events)
    assert out["n_active"] == 2
    assert out["hit_rate_active"] == 0.5
    assert out["hit_rate_baseline"] == 0.25
    by = hindcast.score_by_signal(events, ["persistence"])
    assert by.loc["persistence", "hit_rate"] == 0.5
