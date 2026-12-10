"""Read ensemble 2 m temperature at metro points and build national HDD run tables.

Data: dynamical.org Icechunk stores of ECMWF IFS ENS, ECMWF AIFS ENS and NOAA
GEFS (CC BY 4.0; see README for attribution). Needs the `data` extra.

Daily mean convention used here: trapezoid over the five 6-hourly steps from
06Z to 06Z, which is close to a local calendar day in the central US. From a
00Z run that gives 14 full days (lead 6 h to 342 h).
"""

from __future__ import annotations

from importlib import resources

import numpy as np
import pandas as pd
import xarray as xr

from . import degree_days

DATASETS = {
    "ifs_ens": "ecmwf-ifs-ens-forecast-15-day-0-25-degree",
    "aifs_ens": "ecmwf-aifs-ens-forecast",
    "gefs": "noaa-gefs-forecast-35-day",
}
N_DAYS = 14
_TRAPEZOID = np.array([0.5, 1.0, 1.0, 1.0, 0.5]) / 4.0


def load_metros() -> pd.DataFrame:
    """Top Lower-48 metro areas with Census 2023 population and 2020 gazetteer coordinates."""
    with resources.files("energytracker").joinpath("data/metros.csv").open() as f:
        return pd.read_csv(f)


def open_model(key: str) -> xr.Dataset:
    import dynamical_catalog

    return dynamical_catalog.open(DATASETS[key], chunks=None)


def point_temps_c(ds: xr.Dataset, init, metros: pd.DataFrame) -> xr.DataArray:
    """2 m temperature (degC) at each metro for one init: dims (lead_time, ensemble_member, point)."""
    da = ds["temperature_2m"].sel(init_time=init)
    cols = []
    for lat, lon in zip(metros["lat"], metros["lon"]):
        cols.append(da.sel(latitude=lat, longitude=lon, method="nearest").load().drop_vars(["latitude", "longitude"]))
    out = xr.concat(cols, dim="point").assign_coords(point=np.arange(len(cols)))
    return out.transpose("lead_time", "ensemble_member", "point")


def daily_mean_c(temps: xr.DataArray, n_days: int = N_DAYS) -> xr.DataArray:
    """Daily mean (degC) per forecast day from 6-hourly steps: dims (day, ensemble_member, point)."""
    lead_h = (temps["lead_time"].values / np.timedelta64(1, "h")).astype(int)
    days = []
    for d in range(n_days):
        want = 6 + 24 * d + 6 * np.arange(5)
        idx = [int(np.where(lead_h == h)[0][0]) for h in want]
        block = temps.isel(lead_time=idx)
        w = xr.DataArray(_TRAPEZOID, dims="lead_time")
        days.append((block * w).sum("lead_time", skipna=False))
    return xr.concat(days, dim="day").assign_coords(day=np.arange(1, n_days + 1))


def national_hdd(daily_c: xr.DataArray, metros: pd.DataFrame) -> xr.DataArray:
    """Population-weighted HDD per forecast day and member: dims (day, ensemble_member)."""
    daily_f = daily_c * 9.0 / 5.0 + 32.0
    dd = xr.apply_ufunc(degree_days.hdd, daily_f)
    w = xr.DataArray(metros["population"].to_numpy(dtype=float), dims="point")
    return degree_days.weighted_index(dd, w)


def run_frame(model: str, inits, metros: pd.DataFrame | None = None, ds: xr.Dataset | None = None) -> pd.DataFrame:
    """Long table: model, init, valid_date, member, hdd."""
    metros = load_metros() if metros is None else metros
    ds = open_model(model) if ds is None else ds
    frames = []
    for init in pd.to_datetime(list(inits)):
        hdd = national_hdd(daily_mean_c(point_temps_c(ds, init, metros)), metros)
        df = hdd.to_dataframe("hdd").reset_index()
        df["valid_date"] = init.normalize() + pd.to_timedelta(df["day"] - 1, unit="D")
        df["init"] = init
        df["model"] = model
        frames.append(df[["model", "init", "valid_date", "ensemble_member", "hdd"]])
    return pd.concat(frames, ignore_index=True).rename(columns={"ensemble_member": "member"})


def mean_table(frame: pd.DataFrame, model: str) -> pd.DataFrame:
    """Run table for one model: index init, columns valid_date, values ensemble-mean HDD."""
    sub = frame[frame["model"] == model]
    return sub.groupby(["init", "valid_date"])["hdd"].mean().unstack("valid_date")
