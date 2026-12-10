"""1991-2020 daily HDD normals at the metro stations.

Built by scripts/build_normals.py from airport observations with the same
daily convention as the forecasts.
"""

from __future__ import annotations

from functools import lru_cache
from importlib import resources

import pandas as pd


@lru_cache(maxsize=1)
def load_normals() -> pd.DataFrame:
    """Normals indexed by day of year (1..366); station columns plus `national`."""
    with resources.files("energytracker").joinpath("data/normals_1991_2020.csv").open() as f:
        return pd.read_csv(f, index_col="doy")


def national_normal(dates) -> pd.Series:
    """Population-weighted normal HDD for each date."""
    idx = pd.DatetimeIndex(dates)
    values = load_normals()["national"].reindex(idx.dayofyear).to_numpy()
    return pd.Series(values, index=idx, name="normal_hdd")


def window_normal(start, end) -> float:
    """Total normal HDD over the inclusive date range."""
    return float(national_normal(pd.date_range(start, end, freq="D")).sum())
