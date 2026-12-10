"""500 hPa height fields over North America for regimes and spaghetti maps.

Forecast fields are kept at 1 degree for maps; regimes use every second point
(2 degrees). Only the 00Z step of each forecast day is used.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from . import ingest

LAT_N, LAT_S, LON_W, LON_E = 75.0, 20.0, -170.0, -40.0
NATIVE_STRIDE = 4      # 0.25 deg -> 1 deg
REGIME_STRIDE = 2      # 1 deg -> 2 deg
N_DAYS = 15
VAR = "geopotential_height_500hpa"


def box(da: xr.DataArray, stride: int = NATIVE_STRIDE) -> xr.DataArray:
    """Cut the North America box and thin the grid."""
    return (da.sel(latitude=slice(LAT_N, LAT_S), longitude=slice(LON_W, LON_E))
            .isel(latitude=slice(None, None, stride), longitude=slice(None, None, stride)))


def forecast_z500(ds: xr.Dataset, init) -> xr.DataArray:
    """z500 (m) at 00Z on forecast days 1..15: dims (day, ensemble_member, latitude, longitude)."""
    leads = pd.to_timedelta(24 * np.arange(1, N_DAYS + 1), unit="h")
    da = box(ds[VAR].sel(init_time=init, lead_time=leads)).load()
    da = da.assign_coords(day=("lead_time", np.arange(1, N_DAYS + 1))).swap_dims(lead_time="day")
    return da.transpose("day", "ensemble_member", "latitude", "longitude").astype("float32")


def save(da: xr.DataArray, path: Path) -> None:
    np.savez_compressed(path, z=np.round(da.values).astype("int16"), lat=da["latitude"].values,
                        lon=da["longitude"].values)


def load(path: Path) -> dict:
    with np.load(path) as f:
        return {"z": f["z"].astype("float32"), "lat": f["lat"], "lon": f["lon"]}


def valid_dates(init, n_days: int = N_DAYS) -> pd.DatetimeIndex:
    """Date of the 00Z valid time for each forecast day (day 1 is init + 24 h)."""
    return pd.DatetimeIndex([pd.Timestamp(init).normalize() + pd.Timedelta(days=d) for d in range(1, n_days + 1)])


def open_model(model: str) -> xr.Dataset:
    return ingest.open_model(model)
