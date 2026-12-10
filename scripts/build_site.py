"""Build site/data.json for the static dashboard.

Usage: python scripts/build_site.py RUNS_DIR VERIFICATION_JSON SKILL_JSON LAST_INIT WINDOW_START WINDOW_END
Recent runs are bias-corrected with each model's lead-day bias from SKILL_JSON
before they are summarised, so the three models are on the same footing.
"""

from __future__ import annotations

import glob
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from energytracker import climatology, correction, ingest

sys.path.insert(0, str(Path(__file__).parent))
import first_look

LABELS = {"ifs_ens": "IFS ENS", "aifs_ens": "AIFS ENS", "gefs": "GEFS"}
KIND = {"ifs_ens": "physics", "aifs_ens": "AI", "gefs": "physics"}


def main(argv) -> int:
    runs_dir, verification_json, skill_json, last_init, w0, w1 = argv[1:7]
    last = pd.Timestamp(last_init)
    first = last - pd.Timedelta(days=5)
    verification = json.loads(Path(verification_json).read_text())
    skill = json.loads(Path(skill_json).read_text())
    frames = []
    for m in first_look.MODELS:
        raw = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{runs_dir}/{m}/hdd_*.parquet"))])
        raw = raw[(raw["init"] >= first) & (raw["init"] <= last)]
        bias = pd.Series({int(k): v for k, v in skill["models"][m]["lead_bias"].items()})
        frames.append(correction.apply(raw, bias))
    df = pd.concat(frames, ignore_index=True)
    summary = first_look.summarise(df, pd.Timestamp(w0), pd.Timestamp(w1))
    days = pd.date_range(last, periods=ingest.N_DAYS, freq="D")
    data = {
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%MZ"),
        "latest_init": last.strftime("%Y-%m-%d 00Z"),
        "window": [w0, w1],
        "window_normal": round(climatology.window_normal(w0, w1), 1),
        "total_14_day_normal": round(float(climatology.national_normal(days).sum()), 1),
        "verification_period": verification["period"],
        "models": {},
    }
    for m in first_look.MODELS:
        v = verification["models"][m]
        s = skill["models"][m]["by_lead"]
        data["models"][m] = {
            "label": LABELS[m],
            "kind": KIND[m],
            **{k: summary[m][k] for k in ("total_14_day", "revision_common_days", "n_common_days", "by_valid_day",
                                           "window_mean_by_init", "window_quantiles_by_init", "same_sign_streak")},
            "n_inits": v["n_inits"],
            "by_lead": {d: {"bias_raw": v["by_lead"][d]["bias"], "mae": s[d]["mae_corrected"],
                            "skill": s[d]["skill_corrected"], "spread_skill": s[d]["spread_skill_corrected"]}
                        for d in s},
        }
    out = Path(__file__).parent.parent / "site" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
