"""Statistical post-processing of the national HDD forecast.

Everything is done on departures from the 1991-2020 normal, per lead day:

- shrink: observed = a + b * forecast for one model. b below 1 pulls a low-skill
  lead toward the normal; a removes the bias.
- blend: observed = a + sum(w_m * forecast_m) with w_m >= 0. Weights that sum
  to less than 1 shrink toward the normal at the same time.

Coefficients for lead d are fitted on leads d-window to d+window so that a
single season is enough to estimate them.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from . import climatology, correction


def anomaly_table(frames: dict[str, pd.DataFrame], obs_hdd: pd.Series) -> pd.DataFrame:
    """One row per (init, lead): each model's ensemble-mean departure and the observed departure.

    Only (init, lead) pairs present for every model and with an observation are kept.
    """
    cols = {}
    for model, frame in frames.items():
        f = correction.add_lead(frame)
        cols[model] = f.groupby(["init", "lead", "valid_date"])["hdd"].mean()
    table = pd.concat(cols, axis=1).dropna().reset_index()
    normal = climatology.national_normal(pd.DatetimeIndex(table["valid_date"])).to_numpy()
    for model in frames:
        table[model] = table[model] - normal
    table["obs"] = obs_hdd.reindex(table["valid_date"]).to_numpy() - normal
    return table.dropna(subset=["obs"]).reset_index(drop=True)


def fit(table: pd.DataFrame, models: list[str], window: int = 1) -> dict[int, dict]:
    """Per lead: intercept and non-negative weights for `models` (one model = shrinkage)."""
    out = {}
    for lead in sorted(table["lead"].unique()):
        t = table[(table["lead"] >= lead - window) & (table["lead"] <= lead + window)]
        x, y = t[models].to_numpy(float), t["obs"].to_numpy(float)
        xm, ym = x.mean(axis=0), y.mean()
        w, _ = nnls(x - xm, y - ym)
        out[int(lead)] = {"intercept": float(ym - xm @ w), "weights": dict(zip(models, w.tolist(), strict=True)),
                          "n": len(t)}
    return out


def predict(table: pd.DataFrame, coef: dict[int, dict], models: list[str]) -> np.ndarray:
    """Post-processed departure for every row of `table`."""
    w = np.array([[coef[int(lead)]["weights"][m] for m in models] for lead in table["lead"]])
    a = np.array([coef[int(lead)]["intercept"] for lead in table["lead"]])
    return a + (table[models].to_numpy(float) * w).sum(axis=1)


def debias(train: pd.DataFrame, test: pd.DataFrame, model: str) -> np.ndarray:
    """Baseline: subtract the model's mean error per lead day, estimated on `train`."""
    bias = (train[model] - train["obs"]).groupby(train["lead"]).mean()
    return test[model].to_numpy(float) - test["lead"].map(bias).to_numpy(float)


def mae_by_lead(pred: np.ndarray, table: pd.DataFrame) -> pd.Series:
    return pd.Series(np.abs(pred - table["obs"].to_numpy(float))).groupby(table["lead"].to_numpy()).mean()
