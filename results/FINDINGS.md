# Findings so far

Real data, population-weighted HDD at 50 airport stations.

## Verification: 30 runs, 00Z 27 Oct to 25 Nov 2026

Scored against airport observations, 14 lead days, 420 forecast-day pairs per
model. Full numbers: `verification_2026-10-27_2026-11-25.json` (raw) and
`skill_2026-10-27_2026-11-25.json` (bias-corrected, against climatology).

### Raw

| | IFS ENS | AIFS ENS | GEFS |
|---|---|---|---|
| Station temperature bias, leads 1 to 3 (degF) | -0.82 | -0.94 | +0.62 |
| HDD bias, all leads (HDD per day) | +1.41 | +1.11 | +0.24 |
| MAE, day 1 / 7 / 14 | 0.99 / 1.66 / 3.32 | 1.19 / 1.20 / 3.11 | 0.30 / 1.13 / 3.05 |

### Bias-corrected out of sample, against the 1991-2020 normal

Correction: each model's mean error per lead day, estimated with 3-fold block
cross-validation over init dates. Skill = 1 - MAE / MAE of the normal
(about 4 HDD per day in this period).

| Lead day | IFS ENS | AIFS ENS | GEFS |
|---|---|---|---|
| 1 | 0.89 | 0.90 | 0.93 |
| 4 | 0.81 | 0.85 | 0.88 |
| 7 | 0.69 | 0.77 | 0.71 |
| 10 | 0.47 | 0.55 | 0.41 |
| 12 | 0.24 | 0.27 | 0.28 |
| 14 | 0.06 | 0.07 | -0.03 |

What this supports:

- Both ECMWF systems read about 1 degF colder than the airports, which adds
  1.0 to 1.4 HDD per day at every lead. GEFS is close to unbiased in HDD.
  The offset is present from day 1, so it is most likely grid cell against
  airport site, not forecast error.
- After correction the three are close. GEFS leads on days 1 to 6, AIFS ENS
  on days 7 to 11.
- Skill against the normal falls below 0.3 by day 12 and is near zero by
  day 14 for all three.

What it does not support:

- Any ranking as a general result. This is 30 runs from one autumn month.
- Conclusions about winter cold events. None occurred in the sample.

## Latest runs: 00Z 4 to 9 Dec 2026 (bias-corrected)

- 14-day totals are 240 to 254 HDD against a normal of 292: warmer than
  normal in all three.
- All three turned colder on the 9 Dec run: IFS +2.7, AIFS +1.5, GEFS +7.8 HDD
  over 13 common days.
- For 12 to 17 Dec: IFS 108.7, GEFS 104.5, AIFS 101.0 HDD against a normal
  of 124.6. The spread between models is about 8 HDD after correction.

## Method notes

- Normals: mean daily HDD per station over 1991-2020 from the same airport
  archive, 15-day running mean, population-weighted. Station records are
  incomplete in some years (2016 to 2018 worst; Austin starts in 1999).
- The correction applied to the latest runs uses all 30 verification runs.
