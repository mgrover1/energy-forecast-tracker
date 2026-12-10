"""Pull 500 hPa height fields for one model's 00Z runs and save one file per init.

Usage: python scripts/pull_z500.py MODEL FIRST_INIT LAST_INIT OUT_DIR
Resumable: inits already written are skipped.
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import pandas as pd

from energytracker import fields

warnings.filterwarnings("ignore")


def main(argv) -> int:
    model, first, last, out_dir = argv[1:5]
    out = Path(out_dir) / model
    out.mkdir(parents=True, exist_ok=True)
    ds = fields.open_model(model)
    for init in pd.date_range(first, last, freq="D"):
        path = out / f"z500_{init:%Y%m%d}.npz"
        if path.exists():
            continue
        try:
            da = fields.forecast_z500(ds, init)
        except (KeyError, IndexError, ValueError, OSError) as exc:
            print(model, f"{init:%Y%m%d}", "skipped:", type(exc).__name__, str(exc)[:120], flush=True)
            continue
        if da.isnull().any():
            print(model, f"{init:%Y%m%d}", "skipped: incomplete field", flush=True)
            continue
        fields.save(da, path)
        print(model, f"{init:%Y%m%d}", "ok", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
