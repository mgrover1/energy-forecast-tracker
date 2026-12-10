"""Score signals against what happened next.

`events` has one row per init of the lead model with:
- n_fired: signals firing on that run
- revision: HDD change on that run (sign gives direction of the call)
- verified_error: observed minus forecast HDD for the window, once known
- one boolean column per signal name (optional, for per-signal scores)
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def score(events: pd.DataFrame, min_fired: int = 2) -> dict:
    """Hit rate when the call is active, against all runs as the baseline.

    A "hit" means the observation ended on the same side of the prior forecast
    as the revision pointed: sign(revision) == sign(verified_error + revision).
    """
    ev = events.dropna(subset=["revision", "verified_error"])
    ev = ev[ev["revision"] != 0]
    moved_right_way = np.sign(ev["revision"]) == np.sign(ev["verified_error"] + ev["revision"])
    active = ev["n_fired"] >= min_fired
    return {
        "n_runs": len(ev),
        "n_active": int(active.sum()),
        "hit_rate_active": float(moved_right_way[active].mean()) if active.any() else float("nan"),
        "hit_rate_baseline": float(moved_right_way.mean()) if len(ev) else float("nan"),
        "mae_active": float(ev.loc[active, "verified_error"].abs().mean()) if active.any() else float("nan"),
        "mae_baseline": float(ev["verified_error"].abs().mean()) if len(ev) else float("nan"),
    }


def score_by_signal(events: pd.DataFrame, signal_names) -> pd.DataFrame:
    """Hit rate for each signal on its own."""
    ev = events.dropna(subset=["revision", "verified_error"])
    ev = ev[ev["revision"] != 0]
    hit = np.sign(ev["revision"]) == np.sign(ev["verified_error"] + ev["revision"])
    rows = []
    for name in signal_names:
        on = ev[name].astype(bool)
        rows.append({"signal": name, "n": int(on.sum()),
                     "hit_rate": float(hit[on].mean()) if on.any() else float("nan")})
    return pd.DataFrame(rows).set_index("signal")
