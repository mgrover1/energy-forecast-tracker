"""Signal hindcast: did the signals pick out revisions that moved toward the truth?

Usage: python scripts/signal_hindcast.py RUNS_DIR OBS_PARQUET SKILL_JSON FIRST_INIT LAST_INIT OUT_JSON
For every run and each model as the lead: the revision of the fixed window
(forecast days 4 to 9) against the prior run, the six signals, and whether the
observation ended on the side the revision pointed to.

Forecasts are bias-corrected with the lead-day bias in SKILL_JSON. That bias
was estimated on the same period, so this is an in-sample test.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from energytracker import hindcast, ingest, obs, tracker


def main(argv) -> int:
    runs_dir, obs_path, skill_json, first, last, out_json = argv[1:7]
    skill = json.loads(Path(skill_json).read_text())
    frames = {m: tracker.load_frame(runs_dir, m, pd.Series({int(k): v for k, v in skill["models"][m]["lead_bias"].items()}))
              for m in tracker.MODELS}
    daily_f = obs.daily_mean_f(obs.six_hourly_f(pd.read_parquet(obs_path)))
    obs_hdd = obs.national_hdd(daily_f, ingest.load_metros())

    rows = []
    for lead in tracker.MODELS:
        history = []
        for init in pd.date_range(first, last, freq="D"):
            a = tracker.assess(frames, runs_dir, lead, init, history)
            if a is None:
                continue
            history.append(a["revision"])
            window = tracker.window_dates(init)
            observed = obs_hdd.reindex(window)
            row = {"lead": lead, "init": init, "revision": a["revision"], "n_fired": a["n_fired"],
                   "window_total": a["window_total"],
                   "verified_error": float(observed.sum() - a["window_total"]) if observed.notna().all() else np.nan}
            row.update({s.name: s.fired for s in a["signals"]})
            row.update({f"{s.name}_value": s.value for s in a["signals"]})
            rows.append(row)
    events = pd.DataFrame(rows)
    names = [s for s in ("persistence", "size", "agreement", "regime_shift", "week2_share", "airmass_share")]

    def block(ev: pd.DataFrame) -> dict:
        out = {"all": hindcast.score(ev, min_fired=0)}
        for n in (2, 3, 4):
            out[f"fired_{n}_plus"] = hindcast.score(ev, min_fired=n)
        by = hindcast.score_by_signal(ev, names)
        out["by_signal"] = {k: {"n": int(v["n"]), "hit_rate": None if np.isnan(v["hit_rate"]) else round(float(v["hit_rate"]), 2)}
                            for k, v in by.iterrows()}
        scored = ev.dropna(subset=["verified_error"])
        out["corr_revision_vs_needed"] = round(float(np.corrcoef(scored["revision"], scored["verified_error"] + scored["revision"])[0, 1]), 2)
        out["mean_abs_revision"] = round(float(scored["revision"].abs().mean()), 2)
        return out

    result = {"period": [first, last], "pooled": block(events),
              "by_lead": {m: block(events[events["lead"] == m]) for m in tracker.MODELS}}
    events.to_parquet(Path(out_json).with_suffix(".parquet"))
    Path(out_json).write_text(json.dumps(result, indent=1, default=float))
    for key, b in [("pooled", result["pooled"]), *result["by_lead"].items()]:
        a = b["all"]
        print(f"{key}: runs {a['n_runs']} | hit rate all {a['hit_rate_baseline']:.2f} | "
              + " | ".join(f"{n}+ fired: {b[f'fired_{n}_plus']['hit_rate_active']:.2f} (n={b[f'fired_{n}_plus']['n_active']})" for n in (2, 3, 4))
              + f" | corr {b['corr_revision_vs_needed']} | mean |rev| {b['mean_abs_revision']}")
        print("   by signal:", {k: (v["hit_rate"], v["n"]) for k, v in b["by_signal"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
