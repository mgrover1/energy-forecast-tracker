"""Fit fixed winter weather regimes on analysis 500 hPa heights and save them.

Usage: python scripts/build_regimes.py TRAIN_DIR [N_REGIMES]
Inputs come from scripts/pull_training.py. Writes
src/energytracker/data/regimes_z500.npz and prints a summary.

Method: daily 00Z z500 anomalies (against a 31-day smoothed day-of-year
climatology), November to March, weighted by sqrt(cos latitude), reduced to 10
EOFs and clustered with k-means. Each regime's HDD effect is the mean observed
national HDD departure from normal on the local day ending at that 00Z.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from energytracker import climatology, regimes

WINTER = (11, 12, 1, 2, 3)
CLIM_YEARS = (2000, 2025)
SMOOTH = 31
DEFAULT_K = 6
BOXES = {  # lat0, lat1, lon0, lon1
    "alaska": (55, 70, -165, -135), "west": (35, 55, -130, -110), "plains": (33, 50, -108, -92),
    "east": (33, 50, -90, -70), "greenland": (58, 72, -65, -42),
}
HIGH_LATITUDE_M = 100  # a high-latitude anomaly this large names the regime


def box_means(comp: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> dict[str, float]:
    return {k: float(comp[np.ix_((lat >= a) & (lat <= b), (lon >= c) & (lon <= d))].mean())
            for k, (a, b, c, d) in BOXES.items()}


def name_regime(comp: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> str:
    """Name a composite anomaly (m) by its largest feature."""
    b = box_means(comp, lat, lon)

    def kind(v: float) -> str:
        return "trough" if v < 0 else "ridge"

    if b["greenland"] >= HIGH_LATITUDE_M:
        return "Greenland block"
    if b["alaska"] >= HIGH_LATITUDE_M:
        return "Alaska ridge"
    if b["alaska"] <= -HIGH_LATITUDE_M:
        return f"Alaska trough, eastern {kind(b['east'])}"
    down, where = (b["east"], "eastern") if abs(b["east"]) >= abs(b["plains"]) else (b["plains"], "Plains")
    return f"Western {kind(b['west'])}, {where} {kind(down)}"


def unique_names(names: list[str]) -> list[str]:
    """Names arrive coldest first; tell duplicates apart by that order."""
    out = []
    for i, n in enumerate(names):
        if names.count(n) > 1:
            out.append(f"{n} ({'colder' if names[:i].count(n) == 0 else 'milder'})")
        else:
            out.append(n)
    return out


def main(argv) -> int:
    train = Path(argv[1])
    k = int(argv[2]) if len(argv) > 2 else DEFAULT_K
    with np.load(train / "z500_analysis.npz") as f:
        z, lat, lon = f["z"], f["lat"], f["lon"]
        time = pd.DatetimeIndex(f["time"])
    good = np.isfinite(z).all(axis=(1, 2))  # drop days with missing analysis
    z, time = z[good], time[good]
    in_clim = (time.year >= CLIM_YEARS[0]) & (time.year <= CLIM_YEARS[1])
    clim = np.full((366, *z.shape[1:]), np.nan, dtype="float32")
    for doy in range(1, 367):
        sel = in_clim & (time.dayofyear == doy)
        if sel.any():
            clim[doy - 1] = z[sel].mean(axis=0)
    pad = SMOOTH // 2
    wrapped = np.concatenate([clim[-pad:], clim, clim[:pad]])
    clim = np.stack([np.nanmean(wrapped[i:i + SMOOTH], axis=0) for i in range(366)]).astype("float32")

    weights = np.sqrt(np.cos(np.deg2rad(lat)))[:, None] * np.ones((1, len(lon)))
    anom = z - clim[time.dayofyear - 1]
    winter = np.isin(time.month, WINTER) & in_clim
    x = (anom[winter] * weights).reshape(winter.sum(), -1)
    model = regimes.fit(x, n_eofs=10, n_regimes=k, seed=0)
    labels = regimes.assign(model, x)

    # Observed HDD departure on the local day ending at each 00Z (the previous date).
    obs = pd.read_parquet(train / "obs_hdd_daily.parquet")["hdd"]
    obs = obs[~obs.index.duplicated()]
    local_day = time[winter] - pd.Timedelta(days=1)
    dep = obs.reindex(local_day).to_numpy() - climatology.national_normal(local_day).to_numpy()

    meta = []
    for r in range(k):
        sel = labels == r
        comp = anom[winter][sel].mean(axis=0)
        meta.append({"name": name_regime(comp, lat, lon), "frequency": round(float(sel.mean()), 3),
                     "hdd_departure": round(float(np.nanmean(dep[sel])), 2),
                     "n_days": int(sel.sum()), "n_days_with_obs": int(np.isfinite(dep[sel]).sum())})
    order = np.argsort([-m["hdd_departure"] for m in meta])  # coldest first
    names = unique_names([meta[i]["name"] for i in order])
    meta = [dict(meta[i], name=names[j]) for j, i in enumerate(order)]
    centroids = model.centroids[order]
    comps = np.stack([anom[winter][labels == i].mean(axis=0) for i in order]).astype("float32")

    assigned = labels >= 0
    within = sum(float(np.nansum((dep[labels == r] - np.nanmean(dep[labels == r])) ** 2)) for r in range(k))
    total = float(np.nansum((dep[assigned] - np.nanmean(dep[assigned])) ** 2))

    out = Path(__file__).parent.parent / "src" / "energytracker" / "data" / "regimes_z500.npz"
    np.savez_compressed(out, mean=model.mean.astype("float32"), eofs=model.eofs.astype("float32"),
                        centroids=centroids.astype("float32"), max_dist=np.float32(model.max_dist),
                        lat=lat, lon=lon, clim=np.round(clim).astype("int16"), weights=weights.astype("float32"),
                        composites=np.round(comps).astype("int16"), meta=json.dumps(meta))
    print("training days:", int(winter.sum()), "| unassigned in training:", round(float((labels < 0).mean()), 3),
          "| share of daily HDD variance explained:", round(1 - within / total, 3))
    for m in meta:
        print(" ", m)
    print("wrote", out, round(out.stat().st_size / 1e6, 2), "MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
