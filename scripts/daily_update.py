"""Daily update: find the newest 00Z run present in all three stores, pull the
last six runs, and rebuild site/data.json.

Usage: python scripts/daily_update.py RUNS_DIR VERIFICATION_JSON SKILL_JSON
The fixed window is forecast days 4 to 9 of the newest run, which all six
runs cover.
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
LAST_LEAD_H = 6 + 24 * (ingest.N_DAYS - 1) + 24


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


def main(argv) -> int:
    runs_dir, verification_json, skill_json = argv[1:4]
    available = [set(complete_inits(m)) for m in MODELS]
    common = sorted(set.intersection(*available))
    if not common:
        print("No 00Z run is complete in all three stores; nothing to do.")
        return 1
    last = common[-1]
    first = last - pd.Timedelta(days=N_RUNS - 1)
    print("newest common run:", last, "| pulling from", first, flush=True)
    procs = [subprocess.Popen([sys.executable, str(HERE / "pull_runs.py"), m, str(first.date()), str(last.date()),
                               runs_dir]) for m in MODELS]
    if any(p.wait() != 0 for p in procs):
        print("A pull failed.")
        return 1
    for m in MODELS:
        have = len(list(Path(runs_dir, m).glob("hdd_*.parquet")))
        if not Path(runs_dir, m, f"hdd_{last:%Y%m%d}.parquet").exists():
            print(f"{m}: newest run missing after pull ({have} files); not rebuilding.")
            return 1
    w0, w1 = last + pd.Timedelta(days=3), last + pd.Timedelta(days=8)
    return subprocess.call([sys.executable, str(HERE / "build_site.py"), runs_dir, verification_json, skill_json,
                            str(last.date()), str(w0.date()), str(w1.date())])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
