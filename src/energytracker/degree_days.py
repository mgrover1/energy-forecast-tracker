"""Degree days, spatial weighting and gas-day handling.

Conventions (see docs/design.md):
- Base temperature 65 degF.
- Daily mean is either (Tmax + Tmin) / 2 or the mean of all steps in the day.
- A "gas day" starts at 15:00 UTC (9 a.m. Central Standard Time).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr

BASE_F = 65.0
GAS_DAY_START_UTC = 15


def kelvin_to_f(t_k):
    """Convert Kelvin to degrees Fahrenheit."""
    return (t_k - 273.15) * 9.0 / 5.0 + 32.0


def hdd(tmean_f, base: float = BASE_F):
    """Heating degree days for a daily mean temperature in degF."""
    return np.maximum(base - tmean_f, 0.0)


def cdd(tmean_f, base: float = BASE_F):
    """Cooling degree days for a daily mean temperature in degF."""
    return np.maximum(tmean_f - base, 0.0)


def day_label(times: pd.DatetimeIndex, gas_day: bool = False) -> pd.DatetimeIndex:
    """Label each timestamp (UTC) with the day it belongs to.

    With gas_day=True the day runs 15Z to 15Z and is labelled by its start date.
    """
    times = pd.DatetimeIndex(times)
    if gas_day:
        times = times - pd.Timedelta(hours=GAS_DAY_START_UTC)
    return times.normalize()


def daily_mean(t: xr.DataArray, how: str = "minmax", gas_day: bool = False) -> xr.DataArray:
    """Reduce sub-daily temperature (dim "time") to one value per day (dim "day")."""
    if how not in {"minmax", "mean"}:
        raise ValueError("how must be 'minmax' or 'mean'")
    labels = day_label(pd.DatetimeIndex(t["time"].values), gas_day=gas_day)
    grouped = t.assign_coords(day=("time", labels)).groupby("day")
    if how == "mean":
        return grouped.mean("time")
    return (grouped.max("time") + grouped.min("time")) / 2.0


def weighted_index(dd: xr.DataArray, weights: xr.DataArray, dim: str = "point") -> xr.DataArray:
    """Weighted average of degree days across points (weights need not sum to 1)."""
    w = weights / weights.sum(dim)
    return (dd * w).sum(dim)


def regional_leverage(tmean_f: xr.DataArray, weights: xr.DataArray, dim: str = "point",
                      base: float = BASE_F) -> xr.DataArray:
    """National HDD gained per 1 degF of cooling at each point.

    Equals the point's weight where it is below the base temperature, else 0.
    """
    w = weights / weights.sum(dim)
    return w * (tmean_f < base)
