"""Does post-processing beat plain bias correction?

Usage: python scripts/postprocess_eval.py TRAIN_RUNS TEST_RUNS OBS_DAILY_PARQUET OUT_JSON [TEST_FIRST TEST_LAST]
Fits on every run in TRAIN_RUNS and scores on TEST_RUNS (a different period),
then repeats inside the training period leaving one calendar month out at a
time. Methods: per-lead bias correction (baseline), shrinkage per model,
equal-weight mean of the bias-corrected models, and a weighted blend.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from energytracker import postprocess as pp
from energytracker import tracker

MODELS = tracker.MODELS


def score(train: pd.DataFrame, test: pd.DataFrame) -> dict[str, pd.Series]:
    out = {"normal": pp.mae_by_lead(np.zeros(len(test)), test)}
    base = {m: pp.debias(train, test, m) for m in MODELS}
    for m in MODELS:
        out[f"{m}_debias"] = pp.mae_by_lead(base[m], test)
        out[f"{m}_shrink"] = pp.mae_by_lead(pp.predict(test, pp.fit(train, [m]), [m]), test)
    out["mean_debias"] = pp.mae_by_lead(np.mean(list(base.values()), axis=0), test)
    out["blend"] = pp.mae_by_lead(pp.predict(test, pp.fit(train, MODELS), MODELS), test)
    return out


def summarise(maes: dict[str, pd.Series]) -> dict:
    groups = {"d1_5": range(1, 6), "d6_10": range(6, 11), "d11_14": range(11, 15), "all": range(1, 15)}
    return {k: {g: round(float(v.reindex(list(r)).mean()), 3) for g, r in groups.items()} for k, v in maes.items()}


def main(argv) -> int:
    train_dir, test_dir, obs_path, out_json = argv[1:5]
    obs = pd.read_parquet(obs_path)["hdd"]
    obs = obs[~obs.index.duplicated()]
    train = pp.anomaly_table({m: tracker.load_frame(train_dir, m) for m in MODELS}, obs)
    test = pp.anomaly_table({m: tracker.load_frame(test_dir, m) for m in MODELS}, obs)
    if len(argv) > 6:
        test = test[(test["init"] >= argv[5]) & (test["init"] <= argv[6])].reset_index(drop=True)

    result = {"train": {"inits": int(train["init"].nunique()), "first": str(train["init"].min().date()),
                        "last": str(train["init"].max().date())},
              "test": {"inits": int(test["init"].nunique()), "first": str(test["init"].min().date()),
                       "last": str(test["init"].max().date())},
              "test_mae": summarise(score(train, test))}

    # Leave one calendar month out inside the training period.
    month = train["init"].dt.to_period("M")
    folds = []
    for held in month.unique():
        # Drop training runs whose valid dates reach into the held-out month.
        tr = train[(month != held) & (train["valid_date"].dt.to_period("M") != held)]
        te = train[month == held].reset_index(drop=True)
        folds.append(pd.DataFrame(score(tr.reset_index(drop=True), te)).assign(n=te.groupby("lead").size()))
    cols = [c for c in folds[0].columns if c != "n"]
    n = sum(f["n"] for f in folds)
    pooled = {c: sum(f[c] * f["n"] for f in folds) / n for c in cols}
    result["cv_mae"] = summarise(pooled)
    result["cv_mae_by_lead"] = {c: {int(k): round(float(v), 3) for k, v in s.items()} for c, s in pooled.items()}
    coef = pp.fit(train, MODELS)
    result["blend_weights"] = {str(d): {"intercept": round(c["intercept"], 3),
                                        **{m: round(w, 3) for m, w in c["weights"].items()}} for d, c in coef.items()}
    Path(out_json).write_text(json.dumps(result, indent=1))

    for name in ("cv_mae", "test_mae"):
        print(name, result["train"] if name == "cv_mae" else result["test"])
        print(pd.DataFrame(result[name]).T.to_string())
    print("blend weights (lead: ifs / aifs / gefs / sum):")
    for d, c in coef.items():
        w = c["weights"]
        print(f"  {d:2d}: {w['ifs_ens']:.2f} {w['aifs_ens']:.2f} {w['gefs']:.2f}  sum {sum(w.values()):.2f}  a {c['intercept']:+.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
