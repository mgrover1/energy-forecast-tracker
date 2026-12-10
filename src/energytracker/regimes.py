"""Fixed weather regimes.

Fit once on a long reanalysis record of 500 hPa height anomalies, then assign
forecast members to the nearest regime. Never re-fit per run: if the regimes
move, run-to-run comparison means nothing.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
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
