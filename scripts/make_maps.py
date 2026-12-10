"""Spaghetti maps of the 552 dam 500 hPa height contour for each model.

Usage: python scripts/make_maps.py RUNS_DIR INIT OUT_DIR [DAYS...]
One PNG per model and forecast day: every member's contour (thin), the
contour of the pointwise median (bold), the 10th and 90th percentiles (dashed)
and the 2000-2025 climatological contour (dotted).
"""

from __future__ import annotations

import sys
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from energytracker import fields, regimes

LEVEL_M = 5520
MODELS = {"ifs_ens": ("IFS ENS", "#1f5fa8"), "aifs_ens": ("AIFS ENS", "#c2570c"), "gefs": ("GEFS", "#4a5560")}
DEFAULT_DAYS = (4, 7, 10, 13)
PROJ = ccrs.LambertConformal(central_longitude=-98, central_latitude=42, standard_parallels=(30, 55))
EXTENT = (-128, -62, 21, 58)


def draw(z: np.ndarray, lat: np.ndarray, lon: np.ndarray, clim: np.ndarray | None, clat, clon,
         label: str, color: str, init: pd.Timestamp, valid: pd.Timestamp, day: int, path: Path) -> None:
    fig = plt.figure(figsize=(7.2, 5.0), dpi=130)
    ax = fig.add_axes([0.01, 0.07, 0.98, 0.84], projection=PROJ)
    ax.set_extent(EXTENT, crs=ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND.with_scale("110m"), facecolor="#f3f3f0", edgecolor="none")
    ax.add_feature(cfeature.COASTLINE.with_scale("110m"), linewidth=0.5, edgecolor="#8a9097")
    ax.add_feature(cfeature.BORDERS.with_scale("110m"), linewidth=0.4, edgecolor="#a9aeb4")
    ax.add_feature(cfeature.STATES.with_scale("110m"), linewidth=0.25, edgecolor="#c3c7cc")
    kw = {"levels": [LEVEL_M], "transform": ccrs.PlateCarree()}
    for member in z:
        ax.contour(lon, lat, member, colors=[color], linewidths=0.45, alpha=0.4, **kw)
    p10, p50, p90 = np.percentile(z, [10, 50, 90], axis=0)
    if clim is not None:
        ax.contour(clon, clat, clim, colors=["#5b626b"], linewidths=1.1, linestyles="dotted", **kw)
    ax.contour(lon, lat, p10, colors=["#0b3d6e"], linewidths=1.6, linestyles="dashed", **kw)
    ax.contour(lon, lat, p90, colors=["#a8321a"], linewidths=1.6, linestyles="dashed", **kw)
    ax.contour(lon, lat, p50, colors=["#111417"], linewidths=2.3, **kw)
    ax.spines["geo"].set_linewidth(0.5)
    ax.spines["geo"].set_edgecolor("#8a9097")
    fig.text(0.012, 0.955, f"{label} · 500 hPa 552 dam", fontsize=11, fontweight="bold", color="#1a1d21", va="center")
    fig.text(0.988, 0.955, f"Init 00Z {init:%d %b %Y} · Valid 00Z {valid:%d %b} (day {day})", fontsize=9,
             color="#5b626b", va="center", ha="right")
    handles = [Line2D([], [], color=color, lw=0.8, alpha=0.6, label=f"Members ({z.shape[0]})"),
               Line2D([], [], color="#111417", lw=2.3, label="Median"),
               Line2D([], [], color="#0b3d6e", lw=1.6, ls="dashed", label="10th pct (lower heights)"),
               Line2D([], [], color="#a8321a", lw=1.6, ls="dashed", label="90th pct"),
               Line2D([], [], color="#5b626b", lw=1.1, ls="dotted", label="2000–2025 mean")]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=8, handlelength=2.2,
               columnspacing=1.4, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main(argv) -> int:
    runs_dir, init, out_dir = argv[1:4]
    days = [int(d) for d in argv[4:]] or list(DEFAULT_DAYS)
    init = pd.Timestamp(init)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    default = regimes.load_default().extra
    written = []
    for model, (label, color) in MODELS.items():
        f = fields.load(Path(runs_dir) / model / f"z500_{init:%Y%m%d}.npz")
        valid = fields.valid_dates(init)
        for day in days:
            clim = default["clim"][valid[day - 1].dayofyear - 1]
            name = f"spaghetti_{model}_d{day:02d}.png"
            draw(f["z"][day - 1], f["lat"], f["lon"], clim, default["lat"], default["lon"], label, color,
                 init, valid[day - 1], day, out / name)
            written.append(name)
    print("wrote", len(written), "maps to", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
