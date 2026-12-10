import numpy as np
import pandas as pd
import pytest
import xarray as xr

from energytracker import ingest


def _temps(values_by_hour, n_members=2, n_points=2):
    hours = np.arange(0, 361, 6)
    data = np.array([values_by_hour(h) for h in hours], dtype=float)
    data = np.broadcast_to(data[:, None, None], (len(hours), n_members, n_points)).copy()
    return xr.DataArray(
        data, dims=("lead_time", "ensemble_member", "point"),
        coords={"lead_time": hours.astype("timedelta64[h]").astype("timedelta64[ns]")},
    )


def test_metros_file_loads():
    m = ingest.load_metros()
    assert len(m) == 50 and {"name", "lat", "lon", "population"} <= set(m.columns)
    assert m["lat"].between(24, 50).all() and m["lon"].between(-125, -66).all()


def test_daily_mean_is_trapezoid_over_06z_to_06z():
    daily = ingest.daily_mean_c(_temps(lambda h: 10.0))
    assert daily.sizes["day"] == 14
    assert np.allclose(daily, 10.0)
    # Linear warming of 1 degC per 6 h: day 1 spans leads 6..30, mean is the midpoint value at lead 18.
    daily = ingest.daily_mean_c(_temps(lambda h: h / 6.0))
    assert daily.isel(day=0, ensemble_member=0, point=0).item() == pytest.approx(3.0)
    assert daily.isel(day=1, ensemble_member=0, point=0).item() == pytest.approx(7.0)


def test_national_hdd_weights_by_population():
    daily_c = xr.DataArray([[[0.0, 20.0]]], dims=("day", "ensemble_member", "point"))  # 32 degF and 68 degF
    metros = pd.DataFrame({"population": [1.0, 3.0]})
    hdd = ingest.national_hdd(daily_c, metros)
    assert hdd.item() == pytest.approx(33.0 * 0.25)
