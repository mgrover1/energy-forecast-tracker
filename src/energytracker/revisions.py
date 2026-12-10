"""Run-to-run revisions over a fixed valid window.

Inputs are pandas objects so the logic is easy to test:
- a "run table" is a DataFrame indexed by init time with one column per valid
  day, holding ensemble-mean daily HDD.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def window_total(run_table: pd.DataFrame, start, end) -> pd.Series:
    """Total HDD over valid days [start, end] for each init.

    Inits that do not cover the whole window return NaN, so a shrinking window
    never masquerades as a revision.
    """
    cols = run_table.loc[:, start:end]
    return cols.sum(axis=1, min_count=cols.shape[1])


def revisions(series: pd.Series) -> pd.Series:
    """Change from the previous run."""
    return series.diff()


def same_sign_streak(deltas) -> int:
    """Number of most recent consecutive revisions sharing the latest sign."""
    d = np.asarray(pd.Series(deltas).dropna())
    if d.size == 0 or d[-1] == 0:
        return 0
    sign = np.sign(d[-1])
    n = 0
    for v in d[::-1]:
        if np.sign(v) != sign:
            break
        n += 1
    return n


def typical_change(deltas, lookback: int = 20) -> float:
    """Standard deviation of recent run-to-run changes."""
    d = pd.Series(deltas).dropna().iloc[-lookback:]
    return float(d.std(ddof=0)) if len(d) else float("nan")


def week2_share(delta_by_day, split: int = 7) -> float:
    """Share of the net change that sits after day `split` (0-based)."""
    d = np.asarray(delta_by_day, dtype=float)
    total = d.sum()
    if total == 0:
        return float("nan")
    return float(np.clip(d[split:].sum() / total, 0.0, 1.0))


def timing_vs_airmass(prev_daily, new_daily, max_shift: int = 2) -> dict:
    """Split a revision into a timing part and an air-mass part.

    Finds the whole-day shift of the previous run that best matches the new
    run. The change in window total caused by that shift alone is "timing";
    what is left is "airmass".
    """
    prev = np.asarray(prev_daily, dtype=float)
    new = np.asarray(new_daily, dtype=float)
    if prev.shape != new.shape:
        raise ValueError("runs must cover the same valid days")

    def shifted(x, s):
        if s == 0:
            return x
        out = np.roll(x, s)
        if s > 0:
            out[:s] = x[0]
        else:
            out[s:] = x[-1]
        return out

    best = min(range(-max_shift, max_shift + 1),
               key=lambda s: (float(((shifted(prev, s) - new) ** 2).sum()), abs(s)))
    moved = shifted(prev, best)
    timing = float(moved.sum() - prev.sum())
    airmass = float(new.sum() - moved.sum())
    total = timing + airmass
    return {
        "shift_days": int(best),
        "timing": timing,
        "airmass": airmass,
        "airmass_share": float(abs(airmass) / (abs(timing) + abs(airmass))) if total else float("nan"),
    }
