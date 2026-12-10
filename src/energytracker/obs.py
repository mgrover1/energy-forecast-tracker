"""Station observations reduced to the same daily convention as the forecasts.

Input is hourly airport temperature (degF) with columns station, valid (UTC).
Daily mean uses the same 06Z-to-06Z trapezoid over 6-hourly values as
`ingest.daily_mean_c`, so forecast and observation are like for like.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import degree_days

_TRAPEZOID = np.array([0.5, 1.0, 1.0, 1.0, 0.5]) / 4.0


def six_hourly_f(obs: pd.DataFrame, tolerance_min: int = 40) -> pd.DataFrame:
    """Temperature (degF) at 00, 06, 12, 18Z per station: index time, columns station.

    Takes the report nearest each synoptic hour within `tolerance_min`.
    """
    df = obs[["station", "valid", "tmpf"]].dropna().copy()
    df["valid"] = pd.to_datetime(df["valid"], utc=True).dt.tz_localize(None)
    df["slot"] = df["valid"].dt.round("6h")
    df["gap"] = (df["valid"] - df["slot"]).abs()
    df = df[df["gap"] <= pd.Timedelta(minutes=tolerance_min)]
    df = df.sort_values("gap").drop_duplicates(["station", "slot"])
    return df.pivot(index="slot", columns="station", values="tmpf").sort_index()


def daily_mean_f(six_hourly: pd.DataFrame) -> pd.DataFrame:
    """Daily mean (degF) per local-ish day starting 06Z: index date, columns station.

    A day with any of its five 6-hourly values missing is NaN for that station.
    """
    days = pd.date_range(six_hourly.index.min().normalize(), six_hourly.index.max().normalize(), freq="D")
    rows = {}
    for day in days:
        times = [day + pd.Timedelta(hours=6 + 6 * k) for k in range(5)]
        if not all(t in six_hourly.index for t in times):
            continue
        block = six_hourly.loc[times]
        rows[day] = (block.to_numpy() * _TRAPEZOID[:, None]).sum(axis=0)
    return pd.DataFrame.from_dict(rows, orient="index", columns=six_hourly.columns)


def national_hdd(daily_f: pd.DataFrame, metros: pd.DataFrame, min_weight: float = 0.9) -> pd.Series:
    """Population-weighted observed HDD per day.

    Stations missing on a day are dropped and the weights renormalised; days
    with less than `min_weight` of total population reporting return NaN.
    """
    w = metros.set_index("station")["population"].astype(float).reindex(daily_f.columns)
    dd = degree_days.hdd(daily_f)
    have = dd.notna()
    wsum = have.mul(w, axis=1).sum(axis=1)
    out = dd.mul(w, axis=1).sum(axis=1) / wsum
    return out.where(wsum / w.sum() >= min_weight)
