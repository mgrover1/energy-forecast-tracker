# Regimes, signal hindcast and post-processing

## Regimes

Fitted once by `scripts/build_regimes.py` on NOAA GEFS analysis 500 hPa height
anomalies, Nov to Mar 2000 to 2025 (3932 days), box 20-75N, 170-40W, 10 EOFs,
k-means with k = 6. HDD departure is the mean observed national HDD anomaly
on days in that regime.

| Regime | Frequency | HDD per day vs normal |
|---|---|---|
| Western ridge, eastern trough | 18% | +2.39 |
| Greenland block | 13% | +1.23 |
| Alaska ridge | 12% | +0.44 |
| Western ridge, Plains trough | 16% | -0.83 |
| Alaska trough, eastern ridge | 20% | -2.14 |
| Western trough, eastern ridge | 16% | -2.72 |

5% of days are unassigned. Forecast members are assigned to the same fixed
regimes for all three models.

Limits: regime membership explains 16% of the variance of daily national HDD
departure. Four clusters explained less and put the 9 Dec 2026 Plains trough
in a warm eastern-ridge regime; six separate it.

## Signal hindcast: 00Z 27 Oct to 25 Nov 2026

`scripts/signal_hindcast.py`. One event per run and lead model (90). Window:
forecast days 4 to 9. Revision: window HDD against the prior run. Hit: the
observed window HDD lay on the side of the prior forecast that the revision
pointed to. Regime signal: change in the combined share of the three
colder-than-normal regimes.

| | Hit rate | n |
|---|---|---|
| All revisions | 68% | 90 |
| 3 or more signals fired | 70% | 79 |
| 4 or more signals fired | 80% | 45 |
| Size: revision at least 1 SD | 96% | 25 |
| Agreement: 2 of 3 models | 74% | 77 |
| Week-2 share at least 60% | 70% | 82 |
| Air-mass share at least 50% | 67% | 86 |
| Persistence: 3 runs same sign | 66% | 32 |
| Cold-regime share change at least 10 points | 57% | 23 |

Correlation between the revision and the change still needed: 0.61.

What this supports: revisions in the day 4 to 9 window moved toward the
outcome about two times in three, and large revisions almost always did.

What it does not support:

- Out-of-sample performance. The bias correction and the typical-change
  scale come from the same 30 days.
- 90 independent events. Windows overlap by five days between consecutive
  runs and the three models share the same weather; the effective sample is
  much smaller.
- Persistence, week-2 share, air-mass share and the regime signal as
  filters: none beat the 68% base rate here.
- Any cold-season claim. One autumn month, no cold outbreak.

## Post-processing

`scripts/postprocess_eval.py`, numbers in `postprocess_eval.json`. Fitted on
44 runs from 1 Nov 2025 to 6 Mar 2026 (the runs pulled so far for all three
models), scored on 40 runs from 22 Oct to 8 Dec 2026. MAE of national HDD,
HDD per day.

| Method | Days 1-5 | Days 6-10 | Days 11-14 | All |
|---|---|---|---|---|
| Normal | 3.91 | 3.94 | 4.36 | 4.05 |
| IFS ENS, bias-corrected | 0.68 | 1.48 | 2.39 | 1.46 |
| AIFS ENS, bias-corrected | 0.51 | 1.39 | 2.42 | 1.37 |
| GEFS, bias-corrected | 0.54 | 1.57 | 2.56 | 1.48 |
| Equal-weight mean of the three | 0.42 | 1.40 | 2.39 | 1.33 |
| Weighted blend | 0.48 | 1.34 | 2.30 | 1.31 |

- The blend is 4% better than the best single model and 2% better than a
  plain average. The plain average wins on days 1 to 5.
- Shrinking a single model toward the normal changed its MAE by less than
  0.05 either way. Fitted slopes at days 11 to 14 were above 1, not below:
  last winter's forecasts under-stated large departures.
- Blend weights: AIFS ENS near 1 on days 1 to 6, IFS ENS and AIFS ENS about
  equal on days 8 to 10, GEFS near 0 throughout.
- In last winter's runs IFS ENS had the largest short-lead error after a
  constant bias correction (1.22 against 0.52 for AIFS ENS on days 1 to 5),
  so its station offset is not constant in cold weather.

Not supported: any of this as a stable ranking. 44 training runs, one
winter, and the test period is autumn.
