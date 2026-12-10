"""Fixed weather regimes.

Fit once on a long analysis record of 500 hPa height anomalies, then assign
forecast members to the nearest regime. Never re-fit per run: if the regimes
move, run-to-run comparison means nothing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

UNASSIGNED = -1


@dataclass
class RegimeModel:
    mean: np.ndarray        # (n_grid,)
    eofs: np.ndarray        # (n_eofs, n_grid)
    centroids: np.ndarray   # (n_regimes, n_eofs)
    max_dist: float         # members farther than this from every centroid are unassigned
    names: tuple[str, ...] = ()
    extra: dict = field(default_factory=dict)

    @property
    def n_regimes(self) -> int:
        return self.centroids.shape[0]

    def project(self, fields: np.ndarray) -> np.ndarray:
        return (np.asarray(fields, dtype=float) - self.mean) @ self.eofs.T


def fit(anoms: np.ndarray, n_eofs: int = 10, n_regimes: int = 4, seed: int = 0,
        unassigned_quantile: float = 0.95) -> RegimeModel:
    """Fit regimes on anomalies shaped (n_samples, n_grid).

    Weight the grid by sqrt(cos(lat)) before calling.
    """
    anoms = np.asarray(anoms, dtype=float)
    pca = PCA(n_components=n_eofs, random_state=seed).fit(anoms)
    pcs = pca.transform(anoms)
    km = KMeans(n_clusters=n_regimes, n_init=20, random_state=seed).fit(pcs)
    dist = np.linalg.norm(pcs - km.cluster_centers_[km.labels_], axis=1)
    return RegimeModel(
        mean=pca.mean_,
        eofs=pca.components_,
        centroids=km.cluster_centers_,
        max_dist=float(np.quantile(dist, unassigned_quantile)),
    )


def assign(model: RegimeModel, fields: np.ndarray) -> np.ndarray:
    """Regime label per field shaped (n, n_grid). UNASSIGNED where none fits."""
    pcs = model.project(fields)
    d = np.linalg.norm(pcs[:, None, :] - model.centroids[None, :, :], axis=2)
    labels = d.argmin(axis=1)
    labels[d.min(axis=1) > model.max_dist] = UNASSIGNED
    return labels


def shares(labels: np.ndarray, n_regimes: int) -> np.ndarray:
    """Fraction of members in each regime; the last entry is the unassigned share."""
    labels = np.asarray(labels)
    out = np.array([(labels == k).mean() for k in range(n_regimes)] + [(labels == UNASSIGNED).mean()])
    return out


def hdd_per_point_shift(hdd_by_regime, from_regime: int, to_regime: int, points: float = 10.0) -> float:
    """HDD change if `points` percentage points of members move between two regimes."""
    h = np.asarray(hdd_by_regime, dtype=float)
    return float((h[to_regime] - h[from_regime]) * points / 100.0)


@lru_cache(maxsize=1)
def load_default() -> RegimeModel:
    """The winter regimes shipped with the package (built by scripts/build_regimes.py).

    Regimes are ordered coldest first by observed national HDD departure.
    """
    with resources.files("energytracker").joinpath("data/regimes_z500.npz").open("rb") as f, np.load(f) as z:
        meta = json.loads(str(z["meta"]))
        return RegimeModel(
            mean=z["mean"].astype(float), eofs=z["eofs"].astype(float), centroids=z["centroids"].astype(float),
            max_dist=float(z["max_dist"]), names=tuple(m["name"] for m in meta),
            extra={"lat": z["lat"], "lon": z["lon"], "clim": z["clim"].astype("float32"),
                   "weights": z["weights"].astype(float), "meta": meta,
                   "composites": z["composites"].astype("float32")},
        )


def assign_forecast(z: np.ndarray, valid_dates, lat: np.ndarray, lon: np.ndarray,
                    model: RegimeModel | None = None) -> np.ndarray:
    """Regime label for each (day, member) of a forecast.

    z: heights (m) shaped (day, member, lat, lon) on a grid that contains the
    regime grid; valid_dates: the 00Z date of each day.
    """
    model = load_default() if model is None else model
    ilat = np.array([int(np.where(np.isclose(lat, v))[0][0]) for v in model.extra["lat"]])
    ilon = np.array([int(np.where(np.isclose(lon, v))[0][0]) for v in model.extra["lon"]])
    sub = z[:, :, ilat][:, :, :, ilon]
    doy = pd.DatetimeIndex(valid_dates).dayofyear.to_numpy()
    anom = (sub - model.extra["clim"][doy - 1][:, None]) * model.extra["weights"]
    n_day, n_mem = anom.shape[:2]
    return assign(model, anom.reshape(n_day * n_mem, -1)).reshape(n_day, n_mem)
