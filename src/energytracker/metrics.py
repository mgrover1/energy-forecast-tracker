"""Energy-relevant metrics derived from weather forecasts.

Everything downstream (revisions, verification, regimes, signals, hindcast,
brief) works on any daily series, so adding a metric means adding it here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    up_word: str      # what a higher value means in plain words
    down_word: str
    market: str


METRICS = {
    "hdd": Metric("hdd", "Heating degree days", "HDD", "colder", "warmer", "gas and power demand"),
    "cdd": Metric("cdd", "Cooling degree days", "CDD", "hotter", "cooler", "power demand"),
    "wind_cf": Metric("wind_cf", "Wind capacity factor", "%", "windier", "calmer", "power supply"),
    "solar_cf": Metric("solar_cf", "Solar capacity factor", "%", "sunnier", "cloudier", "power supply"),
    "net_load": Metric("net_load", "Net load", "GW", "tighter", "looser", "power balance"),
}


def wind_capacity_factor(wind_speed, cut_in: float = 3.0, rated: float = 12.0,
                         cut_out: float = 25.0):
    """Generic turbine power curve: cubic between cut-in and rated speed (m/s).

    A stand-in until a fleet-specific curve is fitted against reported generation.
    """
    ws = np.asarray(wind_speed, dtype=float)
    ramp = (ws ** 3 - cut_in ** 3) / (rated ** 3 - cut_in ** 3)
    cf = np.clip(ramp, 0.0, 1.0)
    return np.where((ws < cut_in) | (ws >= cut_out), 0.0, cf)


def net_load(load, wind=0.0, solar=0.0):
    """Demand left for dispatchable generation."""
    return np.asarray(load, dtype=float) - np.asarray(wind, dtype=float) - np.asarray(solar, dtype=float)
