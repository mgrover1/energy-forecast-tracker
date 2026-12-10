# Regimes and signal hindcast

## Regimes

Fitted once by `scripts/build_regimes.py` on NOAA GEFS analysis 500 hPa height
anomalies, Nov to Mar 2000 to 2025 (3932 days), box 20-75N, 170-40W, 10 EOFs,
k-means with k = 4. HDD departure is the mean observed national HDD anomaly
on days in that regime.

| Regime | Frequency | HDD per day vs normal |
|---|---|---|
| Western ridge, eastern trough | 24% | +2.17 |
| Broad trough | 15% | +0.74 |
| Western trough, eastern ridge | 25% | -1.40 |
| Eastern ridge | 30% | -2.11 |

5% of days are unassigned. Forecast members are assigned to the same fixed
regimes for all three models.

Limit: four regimes are coarse. The 9 Dec runs put more than 90% of
member-days for 12 to 17 Dec in "Eastern ridge" although the maps show a
trough over the Plains, because the East Coast ridge and Gulf of Alaska
trough dominate the fit over the whole box.

## Signal hindcast: 00Z 27 Oct to 25 Nov 2026

`scripts/signal_hindcast.py`. One event per run and lead model (90). Window:
forecast days 4 to 9. Revision: window HDD against the prior run. Hit: the
observed window HDD lay on the side of the prior forecast that the revision
pointed to.

| | Hit rate | n |
|---|---|---|
| All revisions | 68% | 90 |
| 3 or more signals fired | 73% | 74 |
| 4 or more signals fired | 81% | 42 |
| Size: revision at least 1 SD | 96% | 25 |
| Regime shift at least 10 points | 79% | 14 |
| Agreement: 2 of 3 models | 74% | 77 |
| Week-2 share at least 60% | 70% | 82 |
| Air-mass share at least 50% | 67% | 86 |
| Persistence: 3 runs same sign | 66% | 32 |

Correlation between the revision and the change still needed: 0.61.

By lead model, 4 or more fired: IFS ENS 100% (11), AIFS ENS 71% (14),
GEFS 76% (17).

What this supports: revisions in the day 4 to 9 window moved toward the
outcome about two times in three, and large revisions almost always did.

What it does not support:

- Out-of-sample performance. The bias correction and the typical-change
  scale come from the same 30 days.
- 90 independent events. Windows overlap by five days between consecutive
  runs and the three models share the same weather; the effective sample is
  much smaller.
- Persistence, week-2 share and air-mass share as filters: none beat the
  68% base rate here.
- Any cold-season claim. One autumn month, no cold outbreak.
