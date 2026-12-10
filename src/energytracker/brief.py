"""Desk brief text from a dashboard state, for any metric."""

from __future__ import annotations

from .metrics import METRICS, Metric
from .signals import Signal, confidence, count_fired

LABELS = {
    "persistence": "same-sign runs",
    "size": "size vs typical change",
    "agreement": "models agreeing",
    "regime_shift": "regime shift",
    "week2_share": "change in week 2",
    "airmass_share": "air mass, not timing",
}


def _signed(x: float) -> str:
    return f"{x:+.0f}".replace("-", "−")


def render(*, init_label: str, total: float, revision: float, vs_consensus: float | None,
           vs_normal: float, where: str, signals: list[Signal], next_run: str,
           metric: Metric = METRICS["hdd"], horizon_label: str = "15-day",
           storage_estimate_bcf: float | None = None) -> str:
    """Short brief. If fewer than two signals fire, say so and stop."""
    fired = count_fired(signals)
    if fired < 2:
        return f"{init_label}\nNo change worth acting on ({fired} of {len(signals)} signals)."

    direction = metric.up_word if revision > 0 else metric.down_word
    unit = metric.unit
    lines = [
        init_label,
        f"Call: {direction}. Confidence: {confidence(signals)}.",
        f"- {horizon_label}: {total:.0f} {unit}. {_signed(revision)} vs prior run, "
        + (f"{_signed(vs_consensus)} vs consensus, " if vs_consensus is not None else "")
        + f"{_signed(vs_normal)} vs normal.",
        f"- Where: {where}.",
        f"- Signals: {fired} of {len(signals)}.",
    ]
    missing = [LABELS.get(s.name, s.name) for s in signals if not s.fired]
    if missing:
        lines.append(f"- Not firing: {', '.join(missing)}.")
    if storage_estimate_bcf is not None:
        lines.append(f"- Storage estimate: {_signed(storage_estimate_bcf)} Bcf.")
    lines.append(f"- Next: {next_run}.")
    return "\n".join(lines)
