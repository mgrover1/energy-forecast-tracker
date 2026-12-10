"""The six signal flags.

Thresholds are starting guesses. The hindcast exists to replace them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

THRESHOLDS = {
    "persistence": 3,        # same-sign runs in a row
    "size": 1.0,             # revision / typical run-to-run change
    "agreement": 2,          # models sharing the sign of the lead model's revision
    "regime_shift": 10.0,    # percentage points, cold-regime share
    "week2_share": 0.60,     # share of the change after day 7
    "airmass_share": 0.50,   # share of the change not explained by timing
}


@dataclass(frozen=True)
class Signal:
    name: str
    value: float
    threshold: float
    fired: bool


def evaluate(*, streak: int, revision: float, typical_change: float, model_revisions,
             regime_change_pts: float, week2_share: float, airmass_share: float,
             thresholds: dict | None = None) -> list[Signal]:
    """Evaluate all six signals for one run of the lead model."""
    th = {**THRESHOLDS, **(thresholds or {})}
    size = abs(revision) / typical_change if typical_change else float("nan")
    lead_sign = np.sign(revision)
    agree = int(sum(1 for r in model_revisions if lead_sign != 0 and np.sign(r) == lead_sign))
    values = {
        "persistence": float(streak),
        "size": float(size),
        "agreement": float(agree),
        "regime_shift": float(abs(regime_change_pts)),
        "week2_share": float(week2_share),
        "airmass_share": float(airmass_share),
    }
    return [Signal(k, v, float(th[k]), bool(np.isfinite(v) and v >= th[k])) for k, v in values.items()]


def count_fired(signals: list[Signal]) -> int:
    return sum(s.fired for s in signals)


def confidence(signals: list[Signal]) -> str:
    """Map the number of firing signals to a three-level confidence."""
    n = count_fired(signals)
    if n >= 5:
        return "high" if n == len(signals) else "medium"
    return "medium" if n >= 4 else "low"
