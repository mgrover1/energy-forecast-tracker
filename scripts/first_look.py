"""First look on real data: pull recent 00Z runs and summarise run-to-run changes.

Usage: python scripts/first_look.py 2026-12-04 2026-12-09 2026-12-12 2026-12-17 out_dir
(first init, last init, fixed window start, fixed window end, output folder)
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import pandas as pd

from energytracker import ingest, revisions

warnings.filterwarnings("ignore")
MODELS = ["ifs_ens", "aifs_ens", "gefs"]


def summarise(df: pd.DataFrame, w0: pd.Timestamp, w1: pd.Timestamp) -> dict:
    out = {}
    for m in MODELS:
        table = ingest.mean_table(df, m)
        latest, prev = table.iloc[-1], table.iloc[-2]
        common = latest.dropna().index.intersection(prev.dropna().index)
        delta = latest[common] - prev[common]
        window = revisions.window_total(table, w0, w1)
        members = (df[(df.model == m) & (df.valid_date >= w0) & (df.valid_date <= w1)]
                   .groupby(["init", "member"]).hdd.sum().unstack())
        q = members.quantile([0.1, 0.25, 0.5, 0.75, 0.9], axis=1).T
        out[m] = {
            "latest_init": str(table.index[-1]),
            "total_14_day": round(float(latest.sum()), 1),
            "revision_common_days": round(float(delta.sum()), 1),
            "n_common_days": len(common),
            "by_valid_day": {k.strftime("%Y-%m-%d"): round(float(v), 2) for k, v in delta.items()},
            "window_mean_by_init": {k.strftime("%Y-%m-%d"): round(float(v), 1) for k, v in window.items()},
            "window_quantiles_by_init": {k.strftime("%Y-%m-%d"): [round(float(x), 1) for x in row]
                                         for k, row in q.iterrows()},
            "same_sign_streak": revisions.same_sign_streak(window.diff()),
            "timing_vs_airmass": revisions.timing_vs_airmass(prev[common].values, latest[common].values),
        }
    return out


def main(argv) -> int:
    first, last, w0, w1, out_dir = argv[1:6]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    inits = pd.date_range(first, last, freq="D")
    frames = [ingest.run_frame(m, inits) for m in MODELS]
    df = pd.concat(frames, ignore_index=True)
    df.to_parquet(out / f"runs_{first}_{last}.parquet")
    summary = summarise(df, pd.Timestamp(w0), pd.Timestamp(w1))
    (out / f"summary_{last}.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
