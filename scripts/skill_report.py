"""Skill against climatology, raw and bias-corrected out of sample.

Usage: python scripts/skill_report.py RUNS_DIR OBS_PARQUET FIRST_INIT LAST_INIT OUT_JSON
Bias correction uses 3-fold block cross-validation over init dates: each
block of runs is corrected with the bias estimated from the other two.
Skill = 1 - MAE(forecast) / MAE(1991-2020 normal), per lead day.
Also writes the full-sample lead bias for use on current runs.
"""

from __future__ import annotations

import glob
import json
import sys

import numpy as np
import pandas as pd

from energytracker import climatology, correction, ingest, obs, verify

MODELS = ["ifs_ens", "aifs_ens", "gefs"]
N_FOLDS = 3


def load_runs(runs_dir: str, model: str, first, last) -> pd.DataFrame:
    files = sorted(glob.glob(f"{runs_dir}/{model}/hdd_*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    return df[(df["init"] >= first) & (df["init"] <= last)]


def scores(frame: pd.DataFrame, obs_hdd: pd.Series) -> pd.DataFrame:
    f = correction.add_lead(frame)
    wide = f.pivot_table(index=["init", "valid_date", "lead"], columns="member", values="hdd")
    y = obs_hdd.reindex(wide.index.get_level_values("valid_date")).to_numpy()
    keep = ~np.isnan(y)
    wide, y = wide[keep], y[keep]
    lead = wide.index.get_level_values("lead")
    normal = climatology.national_normal(wide.index.get_level_values("valid_date")).to_numpy()
    x = wide.to_numpy()
    rows = []
    for d in sorted(set(lead)):
        k = lead == d
        mae = float(np.abs(x[k].mean(axis=1) - y[k]).mean())
        mae_clim = float(np.abs(normal[k] - y[k]).mean())
        rows.append({"lead": int(d), "n": int(k.sum()), "mae": mae, "mae_clim": mae_clim,
                     "skill": 1 - mae / mae_clim, "crps": float(verify.crps_ensemble(x[k], y[k]).mean()),
                     "spread_skill": verify.spread_skill(x[k], y[k])})
    return pd.DataFrame(rows).set_index("lead")


def main(argv) -> int:
    runs_dir, obs_path, first, last, out_json = argv[1:6]
    first, last = pd.Timestamp(first), pd.Timestamp(last)
    daily_f = obs.daily_mean_f(obs.six_hourly_f(pd.read_parquet(obs_path)))
    obs_hdd = obs.national_hdd(daily_f, ingest.load_metros())
    out = {"period": [str(first.date()), str(last.date())], "folds": N_FOLDS, "models": {}}
    for m in MODELS:
        runs = load_runs(runs_dir, m, first, last)
        inits = np.array(sorted(runs["init"].unique()))
        folds = np.array_split(inits, N_FOLDS)
        corrected = []
        for held in folds:
            train = runs[~runs["init"].isin(held)]
            # Drop training runs whose valid dates overlap the held-out block's init span.
            train = train[(train["valid_date"] < held.min()) | (train["init"] > held.max())]
            bias = correction.lead_bias(train, obs_hdd)
            corrected.append(correction.apply(runs[runs["init"].isin(held)], bias))
        raw, cor = scores(runs, obs_hdd), scores(pd.concat(corrected), obs_hdd)
        full_bias = correction.lead_bias(runs, obs_hdd)
        out["models"][m] = {
            "lead_bias": {int(k): round(float(v), 3) for k, v in full_bias.items()},
            "by_lead": {int(d): {
                "n": int(raw.loc[d, "n"]),
                "mae_clim": round(raw.loc[d, "mae_clim"], 2),
                "mae_raw": round(raw.loc[d, "mae"], 2), "skill_raw": round(raw.loc[d, "skill"], 2),
                "mae_corrected": round(cor.loc[d, "mae"], 2), "skill_corrected": round(cor.loc[d, "skill"], 2),
                "crps_corrected": round(cor.loc[d, "crps"], 2),
                "spread_skill_corrected": round(cor.loc[d, "spread_skill"], 2),
            } for d in raw.index},
        }
        print(m, "skill corrected by lead:", [round(cor.loc[d, "skill"], 2) for d in raw.index])
        print("   MAE corrected:", [round(cor.loc[d, "mae"], 2) for d in raw.index])
    print("climatology MAE by lead (ifs pairs):", [v["mae_clim"] for v in out["models"]["ifs_ens"]["by_lead"].values()])
    with open(out_json, "w") as f:
        json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
