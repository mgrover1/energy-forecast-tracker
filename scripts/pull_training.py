"""Pull the regime training set: daily 00Z 500 hPa heights from the NOAA GEFS
analysis (2000 to present) on the 2-degree regime grid, and the daily national
observed HDD for the same years.

Usage: python scripts/pull_training.py OUT_DIR [FIRST_YEAR LAST_YEAR]
Writes OUT_DIR/z500_analysis.npz and OUT_DIR/obs_hdd_daily.parquet.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from energytracker import fields, ingest

sys.path.insert(0, str(Path(__file__).parent))
import build_normals

warnings.filterwarnings("ignore")


def pull_z500(out: Path, first: int, last: int) -> None:
    import dynamical_catalog

    ds = dynamical_catalog.open("noaa-gefs-analysis", chunks=None)
    times = pd.DatetimeIndex(ds["time"].values)
    keep = times[(times.hour == 0) & (times.year >= first) & (times.year <= last)]
    stride = fields.NATIVE_STRIDE * fields.REGIME_STRIDE
    parts = []
    for year in range(first, last + 1):
        sel = keep[keep.year == year]
        if len(sel) == 0:
            continue
        da = fields.box(ds[fields.VAR].sel(time=sel), stride=stride).load()
        parts.append(da)
        print("z500", year, da.shape, "nan", int(np.isnan(da.values).sum()), flush=True)
    import xarray as xr

    z = xr.concat(parts, dim="time")
    np.savez_compressed(out / "z500_analysis.npz", z=z.values.astype("float32"),
                        time=z["time"].values.astype("datetime64[D]").astype(str),
                        lat=z["latitude"].values, lon=z["longitude"].values)


def pull_obs(out: Path, first: int, last: int) -> None:
    metros = ingest.load_metros()
    stations = metros["station"].tolist()
    w = metros.set_index("station")["population"].astype(float)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    rows = []
    for year in range(first, last + 1):
        hdd = build_normals.year_daily_hdd(con, year, stations).reindex(columns=stations)
        have = hdd.notna()
        wsum = have.mul(w, axis=1).sum(axis=1)
        national = (hdd.mul(w, axis=1).sum(axis=1) / wsum).where(wsum / w.sum() >= 0.8)
        rows.append(national.rename("hdd"))
        print("obs", year, "days", int(national.notna().sum()), flush=True)
    pd.concat(rows).to_frame().to_parquet(out / "obs_hdd_daily.parquet")


def main(argv) -> int:
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    first, last = (int(argv[2]), int(argv[3])) if len(argv) > 3 else (2000, 2026)
    which = argv[4] if len(argv) > 4 else "both"
    if which in ("both", "obs"):
        pull_obs(out, first, last)
    if which in ("both", "z500"):
        pull_z500(out, first, last)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
