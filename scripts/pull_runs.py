"""Pull 00Z runs for one model at the metro stations and save per-init files.

Usage: python scripts/pull_runs.py MODEL FIRST_INIT LAST_INIT OUT_DIR
Writes, per init, national HDD per member and the ensemble-mean daily
temperature per station. Skips inits already written, so it can be resumed.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import pandas as pd

from energytracker import ingest

warnings.filterwarnings("ignore")


def main(argv) -> int:
    model, first, last, out_dir = argv[1:5]
    out = Path(out_dir) / model
    out.mkdir(parents=True, exist_ok=True)
    metros = ingest.load_metros()
    ds = ingest.open_model(model)
    for init in pd.date_range(first, last, freq="D"):
        tag = init.strftime("%Y%m%d")
        if (out / f"hdd_{tag}.parquet").exists():
            continue
        try:
            daily_c = ingest.daily_mean_c(ingest.point_temps_c(ds, init, metros))
        except (KeyError, IndexError, ValueError, OSError) as exc:
            # A missing or partial run should not stop the pull.
            print(model, tag, "skipped:", type(exc).__name__, str(exc)[:120], flush=True)
            continue
        valid = init.normalize() + pd.to_timedelta(daily_c["day"].values - 1, unit="D")
        hdd = ingest.national_hdd(daily_c, metros).to_dataframe("hdd").reset_index()
        hdd["valid_date"] = init.normalize() + pd.to_timedelta(hdd["day"] - 1, unit="D")
        hdd["init"], hdd["model"] = init, model
        hdd.rename(columns={"ensemble_member": "member"}).to_parquet(out / f"hdd_{tag}.parquet")
        temps = daily_c.mean("ensemble_member").to_pandas()  # day x point
        temps.columns = metros["station"].tolist()
        temps.index = valid
        temps.index.name = "valid_date"
        temps = temps.reset_index().melt("valid_date", var_name="station", value_name="tmean_c")
        temps["init"], temps["model"] = init, model
        temps.to_parquet(out / f"temps_{tag}.parquet")
        print(model, tag, "ok", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
