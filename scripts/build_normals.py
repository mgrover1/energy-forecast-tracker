"""Build 1991-2020 daily HDD normals at the metro stations from airport observations.

Usage: python scripts/build_normals.py [FIRST_YEAR LAST_YEAR]
Writes src/energytracker/data/normals_1991_2020.csv: one row per day of year
(1..366), one column per station (HDD), plus the population-weighted national
normal. Each day's value is the mean over years, then a 15-day circular
running mean. Uses the same 06Z-06Z daily convention as the forecasts.
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from energytracker import degree_days, ingest, obs

BASE = "https://data.source.coop/dynamical/asos-parquet"
SMOOTH_DAYS = 15


def year_daily_hdd(con, year: int, stations: list[str]) -> pd.DataFrame:
    lst = ",".join(f"'{s}'" for s in stations)
    df = con.execute(f"""
        SELECT station, valid, tmpf FROM read_parquet('{BASE}/year={year}/data.parquet')
        WHERE country = 'US' AND station IN ({lst}) AND tmpf IS NOT NULL
          AND hour(valid AT TIME ZONE 'UTC') IN (23, 0, 5, 6, 11, 12, 17, 18)
    """).fetchdf()
    daily_f = obs.daily_mean_f(obs.six_hourly_f(df))
    return degree_days.hdd(daily_f).where(daily_f.notna())


def main(argv) -> int:
    first, last = (int(argv[1]), int(argv[2])) if len(argv) > 2 else (1991, 2020)
    metros = ingest.load_metros()
    stations = metros["station"].tolist()
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    frames = []
    for year in range(first, last + 1):
        hdd = year_daily_hdd(con, year, stations).reindex(columns=stations)
        frames.append(hdd)
        print(year, "days", len(hdd), "station-days missing", int(hdd.isna().sum().sum()), flush=True)
    allyears = pd.concat(frames)
    by_doy = allyears.groupby(allyears.index.dayofyear).mean().reindex(range(1, 367))
    by_doy.loc[366] = by_doy.loc[[365, 1]].mean() if by_doy.loc[366].isna().all() else by_doy.loc[366]
    pad = SMOOTH_DAYS // 2
    wrapped = pd.concat([by_doy.iloc[-pad:], by_doy, by_doy.iloc[:pad]])
    smooth = wrapped.rolling(SMOOTH_DAYS, center=True, min_periods=1).mean().iloc[pad:-pad]
    smooth.index.name = "doy"
    w = metros.set_index("station")["population"].astype(float)
    smooth["national"] = (smooth[stations] * w).sum(axis=1) / w.sum()
    coverage = allyears.notna().mean().round(3)
    out = Path(__file__).parent.parent / "src" / "energytracker" / "data" / f"normals_{first}_{last}.csv"
    smooth.round(3).to_csv(out)
    print("wrote", out, "| station coverage min", float(coverage.min()), coverage.idxmin(),
          "| national normal 15 Dec", round(float(smooth.loc[349, "national"]), 2),
          "| annual total", round(float(np.nansum(smooth["national"].iloc[:365])), 0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
