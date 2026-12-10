"""Ensemble verification: CRPS, bias and spread-skill."""

from __future__ import annotations

import numpy as np


def crps_ensemble(members, obs) -> np.ndarray:
    """CRPS of an ensemble against observations.

    members: array (..., n_members); obs: array (...).
    Uses CRPS = E|X - y| - 0.5 * E|X - X'|.
    """
    x = np.sort(np.asarray(members, dtype=float), axis=-1)
    y = np.asarray(obs, dtype=float)[..., None]
    n = x.shape[-1]
    term1 = np.abs(x - y).mean(axis=-1)
    # For sorted x: sum_{i<j} (x_j - x_i) = sum_i (2i - n + 1) x_i
    coef = 2 * np.arange(n) - n + 1
    term2 = (coef * x).sum(axis=-1) / (n * n)
    return term1 - term2


def crpss(crps_forecast, crps_reference) -> float:
    """Skill score against a reference such as climatology. 1 is perfect, 0 is no skill."""
    ref = float(np.mean(crps_reference))
    return float(1.0 - np.mean(crps_forecast) / ref) if ref else float("nan")


def bias(members, obs) -> float:
    """Mean error of the ensemble mean."""
    return float(np.mean(np.asarray(members, dtype=float).mean(axis=-1) - np.asarray(obs)))


def spread_skill(members, obs) -> float:
    """Mean ensemble spread divided by RMSE of the ensemble mean. About 1 is reliable."""
    m = np.asarray(members, dtype=float)
    n = m.shape[-1]
    spread = np.sqrt(np.mean(m.var(axis=-1, ddof=1)) * (n + 1) / n)
    rmse = np.sqrt(np.mean((m.mean(axis=-1) - np.asarray(obs)) ** 2))
    return float(spread / rmse) if rmse else float("nan")
