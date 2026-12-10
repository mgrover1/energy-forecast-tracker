"""Daily update: find the newest 00Z run present in all three stores, pull the
last six runs (station HDD and 500 hPa heights), draw the maps and rebuild
site/data.json.

Usage: python scripts/daily_update.py RUNS_DIR VERIFICATION_JSON SKILL_JSON HINDCAST_JSON
"""

from __future__ import annotations

import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from energytracker import ingest

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
MODELS = ["ifs_ens", "aifs_ens", "gefs"]
N_RUNS = 6
LAST_LEAD_H = 360  # the 500 hPa pull needs the 15-day step


def complete_inits(model: str, lookback: int = 8) -> list[pd.Timestamp]:
    """Recent 00Z inits whose final needed lead has data (checked at one point, one member)."""
    ds = ingest.open_model(model)
    inits = pd.DatetimeIndex(ds["init_time"].values)
    inits = inits[inits.hour == 0][-lookback:]
    ok = []
    for init in inits:
        value = ds["temperature_2m"].sel(init_time=init, lead_time=pd.Timedelta(hours=LAST_LEAD_H)).isel(
            ensemble_member=0).sel(latitude=41.96, longitude=-87.93, method="nearest").values
        if np.isfinite(value):
            ok.append(init)
    return ok


def run_all(script: str, first: pd.Timestamp, last: pd.Timestamp, runs_dir: str) -> bool:
    procs = [subprocess.Popen([sys.executable, str(HERE / script), m, str(first.date()), str(last.date()), runs_dir])
             for m in MODELS]
    return all(p.wait() == 0 for p in procs)


def main(argv) -> int:
    runs_dir, verification_json, skill_json, hindcast_json = argv[1:5]
    available = [set(complete_inits(m)) for m in MODELS]
    common = sorted(set.intersection(*available))
    if not common:
        print("No 00Z run is complete in all three stores; nothing to do.")
        return 1
    last = common[-1]
    first = last - pd.Timedelta(days=N_RUNS - 1)
    print("newest common run:", last, "| pulling from", first, flush=True)
    if not (run_all("pull_runs.py", first, last, runs_dir) and run_all("pull_z500.py", first, last, runs_dir)):
        print("A pull failed.")
        return 1
    for m in MODELS:
        for name in (f"hdd_{last:%Y%m%d}.parquet", f"z500_{last:%Y%m%d}.npz"):
            if not Path(runs_dir, m, name).exists():
                print(f"{m}: {name} missing after pull; not rebuilding.")
                return 1
    maps = HERE.parent / "site" / "maps"
    if subprocess.call([sys.executable, str(HERE / "make_maps.py"), runs_dir, str(last.date()), str(maps)]) != 0:
        return 1
    return subprocess.call([sys.executable, str(HERE / "build_site.py"), runs_dir, verification_json, skill_json,
                            hindcast_json, str(last.date())])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
