# Findings so far

Real data, population-weighted HDD at 50 airport stations.

## Verification: 30 runs, 00Z 27 Oct to 25 Nov 2026

Scored against airport observations, 14 lead days, 420 forecast-day pairs per model.
Full numbers: `verification_2026-10-27_2026-11-25.json`.

| | IFS ENS | AIFS ENS | GEFS |
|---|---|---|---|
| Station temperature bias, leads 1 to 3 (degF) | -0.82 | -0.94 | +0.62 |
| HDD bias, all leads (HDD per day) | +1.41 | +1.11 | +0.24 |
| Raw MAE, day 1 / 7 / 14 | 0.99 / 1.66 / 3.32 | 1.19 / 1.20 / 3.11 | 0.30 / 1.13 / 3.05 |
| Debiased MAE, day 1 / 7 / 14 | 0.36 / 0.98 / 2.61 | 0.32 / 0.84 / 2.64 | 0.25 / 1.08 / 2.77 |
| Debiased spread/skill, day 7 | 0.97 | 1.27 | 1.05 |

What this supports:

- Both ECMWF systems read about 1 degF colder than the airports, which adds
  1.0 to 1.4 HDD per day at every lead. GEFS is close to unbiased in HDD.
- The bias is a level offset, present from day 1, so it is most likely
  grid cell against airport site, not forecast error. Per-station bias
  correction is the fix.
- After removing the bias the three are close. AIFS ENS has the lowest error
  from about day 5 to day 10; all three converge by day 14.

What it does not support:

- Any ranking as a general result. This is 30 runs from one month, and the
  bias removal is in-sample.
- Skill against climatology. No normals are built yet.

## Latest runs: 00Z 4 to 9 Dec 2026

- All three turned colder on the 9 Dec run: IFS +1.9, AIFS +1.4, GEFS +6.7 HDD
  over 13 common days.
- For 12 to 17 Dec, raw totals are IFS 117.4, AIFS 107.1, GEFS 105.6 HDD.
  IFS and AIFS share a similar bias, so most of the 10 HDD gap between them
  is a real forecast difference. Roughly 7 of the 12 HDD gap between IFS and
  GEFS is the systematic offset.
