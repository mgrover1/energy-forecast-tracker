"""Verify pulled runs against airport observations.

Usage: python scripts/verify_runs.py RUNS_DIR OBS_PARQUET FIRST_INIT LAST_INIT OUT_JSON
Scores national HDD by lead day for each model (bias, MAE, CRPS, spread-skill),
raw and after removing each lead day's mean bias, plus the station temperature
bias behind any level difference.

The bias removal is in-sample (same runs used to estimate and to score), so
the debiased scores are optimistic. Use them to compare models, not as
operational skill.
"""

from __future__ import annotations

import glob
import json
import sys

import numpy as np
import pandas as pd

from energytracker import ingest, obs, verify

MODELS = ["ifs_ens", "aifs_ens", "gefs"]


def load(runs_dir: str, kind: str, model: str) -> pd.DataFrame:
    files = sorted(glob.glob(f"{runs_dir}/{model}/{kind}_*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def score(members: np.ndarray, y: np.ndarray) -> dict:
    b = verify.bias(members, y)
    debiased = members - b
    return {
        "n": len(y),
        "bias": round(b, 2),
        "mae": round(float(np.abs(members.mean(axis=1) - y).mean()), 2),
        "crps": round(float(verify.crps_ensemble(members, y).mean()), 2),
        "spread_skill": round(verify.spread_skill(members, y), 2),
        "mae_debiased": round(float(np.abs(debiased.mean(axis=1) - y).mean()), 2),
        "crps_debiased": round(float(verify.crps_ensemble(debiased, y).mean()), 2),
        "spread_skill_debiased": round(verify.spread_skill(debiased, y), 2),
    }


def main(argv) -> int:
    runs_dir, obs_path, first, last, out_json = argv[1:6]
    metros = ingest.load_metros()
    daily_f = obs.daily_mean_f(obs.six_hourly_f(pd.read_parquet(obs_path)))
    obs_hdd = obs.national_hdd(daily_f, metros)
    first, last = pd.Timestamp(first), pd.Timestamp(last)

    out = {"period": [str(first.date()), str(last.date())], "models": {}}
    for m in MODELS:
        hdd = load(runs_dir, "hdd", m)
        hdd = hdd[(hdd["init"] >= first) & (hdd["init"] <= last)]
        wide = hdd.pivot_table(index=["init", "valid_date"], columns="member", values="hdd")
        wide["obs"] = obs_hdd.reindex(wide.index.get_level_values("valid_date")).to_numpy()
        wide = wide.dropna()
        lead = (wide.index.get_level_values("valid_date") - wide.index.get_level_values("init")).days + 1
        members = wide.drop(columns="obs").to_numpy()
        y = wide["obs"].to_numpy()
        by_lead = {d: score(members[lead == d], y[lead == d])
                   for d in range(1, ingest.N_DAYS + 1) if (lead == d).any()}
        temps = load(runs_dir, "temps", m)
        temps = temps[(temps["init"] >= first) & (temps["init"] <= last)].copy()
        temps["lead"] = (temps["valid_date"] - temps["init"]).dt.days + 1
        obs_long = daily_f.stack().rename("obs_f").rename_axis(["valid_date", "station"]).reset_index()
        t = temps.merge(obs_long, on=["valid_date", "station"]).dropna()
        t["err_f"] = t["tmean_c"] * 9 / 5 + 32 - t["obs_f"]
        early = t[t["lead"] <= 3]
        out["models"][m] = {
            "n_inits": int(hdd["init"].nunique()),
            "n_pairs": len(wide),
            "bias_all_leads": round(verify.bias(members, y), 2),
            "by_lead": by_lead,
            "temp_bias_f_leads_1_3": round(float(early["err_f"].mean()), 2),
            "station_temp_bias_f_leads_1_3": early.groupby("station")["err_f"].mean().round(2).to_dict(),
        }
    out["obs"] = {"days": int(obs_hdd.notna().sum()), "mean_hdd": round(float(obs_hdd.mean()), 2)}
    with open(out_json, "w") as f:
        json.dump(out, f, indent=1)
    for m, v in out["models"].items():
        print(m, "inits", v["n_inits"], "pairs", v["n_pairs"], "HDD bias", v["bias_all_leads"],
              "temp bias F (leads 1-3)", v["temp_bias_f_leads_1_3"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
