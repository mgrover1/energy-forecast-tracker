"""Build site/data.json for the static dashboard.

Usage: python scripts/build_site.py RUNS_DIR VERIFICATION_JSON SKILL_JSON HINDCAST_JSON LAST_INIT
Recent runs are bias-corrected with each model's lead-day bias from SKILL_JSON
before they are summarised, so the three models are on the same footing. The
window is forecast days 4 to 9 of the newest run.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from energytracker import climatology, ingest, regimes, tracker

sys.path.insert(0, str(Path(__file__).parent))
import first_look

LABELS = {"ifs_ens": "IFS ENS", "aifs_ens": "AIFS ENS", "gefs": "GEFS"}
KIND = {"ifs_ens": "physics", "aifs_ens": "AI", "gefs": "physics"}
SIGNAL_LABELS = {
    "persistence": "Same-sign runs in a row", "size": "Revision ÷ typical change",
    "agreement": "Models agreeing on sign", "regime_shift": "Cold-regime share change, pts",
    "week2_share": "Share of change after day 6", "airmass_share": "Share from air mass, not timing",
}
MAP_DAYS = (4, 7, 10, 13)


def clean(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else x


def main(argv) -> int:
    runs_dir, verification_json, skill_json, hindcast_json, last_init = argv[1:6]
    last = pd.Timestamp(last_init)
    first = last - pd.Timedelta(days=tracker.N_RUNS - 1)
    verification = json.loads(Path(verification_json).read_text())
    skill = json.loads(Path(skill_json).read_text())
    hind = json.loads(Path(hindcast_json).read_text())
    events = pd.read_parquet(Path(hindcast_json).with_suffix(".parquet"))
    frames = {m: tracker.load_frame(runs_dir, m, pd.Series({int(k): v for k, v in skill["models"][m]["lead_bias"].items()}))
              for m in tracker.MODELS}
    recent = pd.concat([f[(f["init"] >= first) & (f["init"] <= last)] for f in frames.values()], ignore_index=True)
    window = tracker.window_dates(last)
    w0, w1 = str(window[0].date()), str(window[-1].date())
    summary = first_look.summarise(recent, window[0], window[-1])
    days = pd.date_range(last, periods=ingest.N_DAYS, freq="D")
    reg = regimes.load_default()
    data = {
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%MZ"),
        "latest_init": last.strftime("%Y-%m-%d 00Z"),
        "window": [w0, w1],
        "window_normal": round(climatology.window_normal(w0, w1), 1),
        "total_14_day_normal": round(float(climatology.national_normal(days).sum()), 1),
        "verification_period": verification["period"],
        "regimes": [{"name": m["name"], "hdd_departure": m["hdd_departure"], "frequency": m["frequency"]}
                    for m in reg.extra["meta"]],
        "maps": {"days": list(MAP_DAYS),
                 "valid": [str((last + pd.Timedelta(days=d)).date()) for d in MAP_DAYS]},
        "hindcast": {
            "period": hind["period"], "n": hind["pooled"]["all"]["n_runs"],
            "hit_rate_all": round(hind["pooled"]["all"]["hit_rate_baseline"], 2),
            "hit_rate_4_plus": round(hind["pooled"]["fired_4_plus"]["hit_rate_active"], 2),
            "n_4_plus": hind["pooled"]["fired_4_plus"]["n_active"],
            "by_signal": hind["pooled"]["by_signal"],
        },
        "models": {},
    }
    inits = pd.date_range(first, last, freq="D")
    for m in first_look.MODELS:
        v, s = verification["models"][m], skill["models"][m]["by_lead"]
        shares = {str(i.date()): tracker.regime_shares(runs_dir, m, i, window) for i in inits}
        history = events[(events["lead"] == m)]["revision"].tolist()
        a = tracker.assess(frames, runs_dir, m, last, history)
        data["models"][m] = {
            "label": LABELS[m],
            "kind": KIND[m],
            **{k: summary[m][k] for k in ("total_14_day", "revision_common_days", "n_common_days", "by_valid_day",
                                           "window_mean_by_init", "window_quantiles_by_init", "same_sign_streak")},
            "n_inits": v["n_inits"],
            "by_lead": {d: {"bias_raw": v["by_lead"][d]["bias"], "mae": s[d]["mae_corrected"],
                            "skill": s[d]["skill_corrected"], "spread_skill": s[d]["spread_skill_corrected"]}
                        for d in s},
            "regime_shares_by_init": {k: (None if x is None else [round(float(y) * 100, 1) for y in x])
                                      for k, x in shares.items()},
            "window_revision": None if a is None else round(a["revision"], 1),
            "signals": [] if a is None else [
                {"name": SIGNAL_LABELS[x.name], "key": x.name, "value": clean(round(float(x.value), 2)),
                 "threshold": x.threshold, "fired": x.fired} for x in a["signals"]],
            "n_fired": None if a is None else a["n_fired"],
        }
    out = Path(__file__).parent.parent / "site" / "data.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=1))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
