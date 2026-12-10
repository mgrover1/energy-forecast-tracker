"""Put the pieces together for one run: fixed-window revisions, regime shares and signals.

Works from files written by scripts/pull_runs.py and scripts/pull_z500.py.
The window is forecast days 4 to 9 of the run being assessed, which the five
earlier 00Z runs also cover.
"""

from __future__ import annotations

import glob
from pathlib import Path

import numpy as np
import pandas as pd

from . import correction, fields, ingest, regimes, revisions, signals

MODELS = ["ifs_ens", "aifs_ens", "gefs"]
N_RUNS = 6
MIN_HISTORY = 5


def window_dates(init) -> pd.DatetimeIndex:
    init = pd.Timestamp(init).normalize()
    return pd.date_range(init + pd.Timedelta(days=3), init + pd.Timedelta(days=8), freq="D")


def load_frame(runs_dir, model: str, lead_bias: pd.Series | None = None) -> pd.DataFrame:
    """All pulled HDD runs for a model as one long frame, bias-corrected if a lead bias is given."""
    files = sorted(glob.glob(f"{runs_dir}/{model}/hdd_*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    return correction.apply(df, lead_bias) if lead_bias is not None else df


def window_totals(frame: pd.DataFrame, model: str, init) -> pd.Series:
    """Ensemble-mean window HDD for the six runs ending at `init` (NaN where a run is missing)."""
    init = pd.Timestamp(init)
    dates = window_dates(init)
    table = ingest.mean_table(frame, model)
    inits = pd.date_range(init - pd.Timedelta(days=N_RUNS - 1), init, freq="D")
    return revisions.window_total(table.reindex(inits), dates[0], dates[-1])


def day_delta(frame: pd.DataFrame, model: str, init) -> tuple[np.ndarray, np.ndarray]:
    """(previous run, latest run) daily HDD over their common valid days."""
    init = pd.Timestamp(init)
    table = ingest.mean_table(frame, model)
    latest, prev = table.loc[init], table.loc[init - pd.Timedelta(days=1)]
    common = latest.dropna().index.intersection(prev.dropna().index)
    return prev[common].to_numpy(), latest[common].to_numpy()


def regime_shares(runs_dir, model: str, run_init, dates) -> np.ndarray | None:
    """Share of member-days in each regime over local days `dates`, for the run at `run_init`.

    Uses the 00Z field at the end of each local day. Last entry is unassigned.
    """
    run_init = pd.Timestamp(run_init)
    path = Path(runs_dir) / model / f"z500_{run_init:%Y%m%d}.npz"
    if not path.exists():
        return None
    f = fields.load(path)
    days = np.array([(d - run_init.normalize()).days + 1 for d in pd.DatetimeIndex(dates)])
    if days.min() < 1 or days.max() > f["z"].shape[0]:
        return None
    valid = fields.valid_dates(run_init)[days - 1]
    labels = regimes.assign_forecast(f["z"][days - 1], valid, f["lat"], f["lon"])
    return regimes.shares(labels.ravel(), regimes.load_default().n_regimes)


def cold_share(shares: np.ndarray) -> float:
    """Combined share of the regimes that run colder than normal."""
    meta = regimes.load_default().extra["meta"]
    return float(sum(shares[i] for i, m in enumerate(meta) if m["hdd_departure"] > 0))


def assess(frames: dict[str, pd.DataFrame], runs_dir, lead: str, init, history=()) -> dict | None:
    """Revision and signals for `lead` at `init`. `history` holds the lead model's earlier revisions."""
    init = pd.Timestamp(init)
    totals = {m: window_totals(frames[m], m, init) for m in MODELS}
    if totals[lead].isna().any():
        return None
    revs = {m: float(totals[m].iloc[-1] - totals[m].iloc[-2]) for m in MODELS}
    prev, latest = day_delta(frames[lead], lead, init)
    delta = latest - prev
    timing = revisions.timing_vs_airmass(prev, latest)
    hist = pd.Series(list(history), dtype=float).dropna()
    typical = float(hist.std(ddof=0)) if len(hist) >= MIN_HISTORY else float("nan")
    dates = window_dates(init)
    now = regime_shares(runs_dir, lead, init, dates)
    before = regime_shares(runs_dir, lead, init - pd.Timedelta(days=1), dates)
    known = now is not None and before is not None
    regime_change = (cold_share(now) - cold_share(before)) * 100 if known else float("nan")
    sig = signals.evaluate(
        streak=revisions.same_sign_streak(totals[lead].diff()),
        revision=revs[lead], typical_change=typical,
        model_revisions=[v for v in revs.values() if np.isfinite(v)],
        regime_change_pts=regime_change,
        week2_share=revisions.week2_share(delta, split=6),
        airmass_share=timing["airmass_share"],
    )
    return {
        "init": init, "lead": lead, "revision": revs[lead], "revisions": revs,
        "window_total": float(totals[lead].iloc[-1]), "prior_total": float(totals[lead].iloc[-2]),
        "typical_change": typical, "regime_change_pts": regime_change,
        "regime_shares": None if now is None else now.tolist(),
        "signals": sig, "n_fired": signals.count_fired(sig),
    }
