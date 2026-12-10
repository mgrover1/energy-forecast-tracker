"""Lead-dependent bias correction for the national index.

The bias is estimated per forecast day as mean(ensemble mean - observed) over
a set of training runs, then subtracted from every member. Simple on purpose:
verification showed the error is mostly a level offset present from day 1.
"""

from __future__ import annotations

import pandas as pd


def add_lead(frame: pd.DataFrame) -> pd.DataFrame:
    """Add a 1-based forecast `lead` day column to a long run frame."""
    out = frame.copy()
    out["lead"] = (out["valid_date"] - out["init"].dt.normalize()).dt.days + 1
    return out


def lead_bias(frame: pd.DataFrame, obs_hdd: pd.Series, value: str = "hdd") -> pd.Series:
    """Mean forecast-minus-observed by lead day. `frame` is long: init, valid_date, member, value."""
    f = add_lead(frame)
    mean = f.groupby(["init", "valid_date", "lead"])[value].mean().reset_index()
    mean["obs"] = obs_hdd.reindex(mean["valid_date"]).to_numpy()
    mean = mean.dropna(subset=["obs"])
    return (mean[value] - mean["obs"]).groupby(mean["lead"]).mean().rename("bias")


def apply(frame: pd.DataFrame, bias: pd.Series, value: str = "hdd", floor: float = 0.0) -> pd.DataFrame:
    """Subtract the lead-day bias from every member; values are floored at `floor`."""
    f = add_lead(frame)
    f[value] = (f[value] - f["lead"].map(bias).fillna(0.0)).clip(lower=floor)
    return f.drop(columns="lead")
