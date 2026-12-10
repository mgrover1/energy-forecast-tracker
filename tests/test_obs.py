import numpy as np
import pandas as pd
import pytest

from energytracker import obs


def _hourly(station, start, hours, temp):
    times = pd.date_range(start, periods=hours, freq="h", tz="UTC") - pd.Timedelta(minutes=7)
    return pd.DataFrame({"station": station, "valid": times, "tmpf": temp})


def test_six_hourly_takes_nearest_report_within_tolerance():
    df = _hourly("AAA", "2026-11-01 00:00", 30, np.arange(30.0))
    six = obs.six_hourly_f(df)
    # Reports are at :53, so the value for 06Z is the report at 05:53 (index 6).
    assert six.loc[pd.Timestamp("2026-11-01 06:00"), "AAA"] == 6.0
    late = pd.DataFrame({"station": ["AAA"], "valid": pd.to_datetime(["2026-11-01 06:50"], utc=True), "tmpf": [1.0]})
    assert obs.six_hourly_f(late).empty


def test_daily_mean_matches_forecast_convention_and_needs_all_five_values():
    df = pd.concat([_hourly("AAA", "2026-11-01 00:00", 80, 50.0), _hourly("BBB", "2026-11-01 00:00", 80, 30.0)])
    daily = obs.daily_mean_f(obs.six_hourly_f(df))
    assert daily.loc[pd.Timestamp("2026-11-01"), "AAA"] == pytest.approx(50.0)
    assert daily.loc[pd.Timestamp("2026-11-02"), "BBB"] == pytest.approx(30.0)
    assert pd.Timestamp("2026-11-04") not in daily.index  # day not fully covered


def test_national_hdd_renormalises_and_masks_thin_days():
    daily = pd.DataFrame({"AAA": [45.0, 45.0], "BBB": [55.0, np.nan]},
                         index=pd.to_datetime(["2026-11-01", "2026-11-02"]))
    metros = pd.DataFrame({"station": ["AAA", "BBB"], "population": [1.0, 3.0]})
    out = obs.national_hdd(daily, metros)
    assert out.iloc[0] == pytest.approx(0.25 * 20 + 0.75 * 10)
    assert np.isnan(out.iloc[1])  # only 25% of population reporting
    assert obs.national_hdd(daily, metros, min_weight=0.2).iloc[1] == pytest.approx(20.0)
