"""Build site/data.json for the static dashboard from pulled runs and verification.

Usage: python scripts/build_site.py RUNS_DIR VERIFICATION_JSON LAST_INIT WINDOW_START WINDOW_END
"""

from __future__ import annotations

import glob
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import first_look

LABELS = {"ifs_ens": "IFS ENS", "aifs_ens": "AIFS ENS", "gefs": "GEFS"}
KIND = {"ifs_ens": "physics", "aifs_ens": "AI", "gefs": "physics"}


def main(argv) -> int:
    runs_dir, verification_json, last_init, w0, w1 = argv[1:6]
    last = pd.Timestamp(last_init)
    first = last - pd.Timedelta(days=5)
    frames = []
    for m in first_look.MODELS:
        for f in sorted(glob.glob(f"{runs_dir}/{m}/hdd_*.parquet")):
            frames.append(pd.read_parquet(f))
    df = pd.concat(frames, ignore_index=True)
    df = df[(df["init"] >= first) & (df["init"] <= last)]
    summary = first_look.summarise(df, pd.Timestamp(w0), pd.Timestamp(w1))
    verification = json.loads(Path(verification_json).read_text())
    data = {
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%MZ"),
        "latest_init": last.strftime("%Y-%m-%d 00Z"),
        "window": [w0, w1],
        "verification_period": verification["period"],
        "models": {},
    }
    for m in first_look.MODELS:
        v = verification["models"][m]
        data["models"][m] = {
            "label": LABELS[m],
            "kind": KIND[m],
            **{k: summary[m][k] for k in ("total_14_day", "revision_common_days", "n_common_days", "by_valid_day",
                                           "window_mean_by_init", "window_quantiles_by_init", "same_sign_streak")},
            "verification": {"n_inits": v["n_inits"], "bias_all_leads": v["bias_all_leads"],
                             "temp_bias_f_leads_1_3": v["temp_bias_f_leads_1_3"], "by_lead": v["by_lead"]},
        }
    out = Path(__file__).parent.parent / "site" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
