"""EIA storage weeks and the HDD-to-storage regression.

EIA storage weeks end at 9 a.m. Central on Friday, so sum degree days over
gas days Friday through Thursday.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def storage_week_sums(daily: pd.Series) -> pd.Series:
    """Sum a daily (gas-day labelled) series into weeks ending on the report Friday.

    Gas days Friday..Thursday are labelled by the following Friday. Incomplete
    weeks are dropped.
    """
    daily = daily.sort_index()
    idx = pd.DatetimeIndex(daily.index)
    # Friday is weekday 4. Days Fri..Thu map to the next Friday.
    days_ahead = (4 - idx.weekday - 1) % 7 + 1
    week_end = idx + pd.to_timedelta(days_ahead, unit="D")
    grouped = daily.groupby(week_end)
    sums = grouped.sum()
    return sums[grouped.count() == 7]


def fit_linear(hdd_week: pd.Series, net_change_bcf: pd.Series) -> dict:
    """Least-squares fit: storage change = intercept + slope * weekly HDD."""
    df = pd.concat([hdd_week.rename("hdd"), net_change_bcf.rename("bcf")], axis=1).dropna()
    slope, intercept = np.polyfit(df["hdd"], df["bcf"], 1)
    resid = df["bcf"] - (intercept + slope * df["hdd"])
    return {
        "slope_bcf_per_hdd": float(slope),
        "intercept_bcf": float(intercept),
        "rmse_bcf": float(np.sqrt((resid ** 2).mean())),
        "n": len(df),
    }


def predict(fit: dict, hdd_week: float) -> float:
    return fit["intercept_bcf"] + fit["slope_bcf_per_hdd"] * hdd_week
