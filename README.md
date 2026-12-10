# energy-forecast-tracker

Tracks how weather-driven energy forecasts change from run to run, turns the
changes into a small set of signals, and scores those signals with a hindcast.

It works on any daily energy metric derived from ensemble weather forecasts:

| Metric | Market it speaks to |
|---|---|
| Heating degree days | Gas and power demand |
| Cooling degree days | Power demand |
| Wind capacity factor | Power supply |
| Solar capacity factor | Power supply |
| Net load | Power balance |

The first build targets heating degree days from three ensembles (ECMWF IFS
ENS, ECMWF AIFS ENS, NOAA GEFS). The rest of the pipeline is metric-agnostic.

## Status

- Ingest runs on real data: population-weighted HDD at 50 metro areas for all
  three ensembles, 14 forecast days per 00Z run. First pull: runs of
  4 to 9 Dec 2026, in `results/`.
- Not yet built: climatology ("vs normal"), verification against
  observations, regimes on real fields, the hindcast runner, the dashboard
  front end, gas or load weights.
- Nothing in `results/` has been verified against observations. Level
  differences between models there are observations, not conclusions.

## Ground rules

- Public data only. No employer data, code or hardware.
- Every number shown to anyone comes from a real run, never from the mock-ups.

## Layout

| Path | What |
|---|---|
| `src/energytracker/ingest.py` | Read ensembles at metro points, build HDD run tables |
| `src/energytracker/data/metros.csv` | 50 Lower-48 metros, population and coordinates |
| `src/energytracker/metrics.py` | Metric registry, wind power curve, net load |
| `src/energytracker/degree_days.py` | Degree days, weighting, gas-day handling |
| `src/energytracker/revisions.py` | Fixed-window revisions, streaks, timing vs air mass |
| `src/energytracker/verify.py` | CRPS, bias, spread-skill |
| `src/energytracker/regimes.py` | Fixed weather regimes, member assignment |
| `src/energytracker/signals.py` | The six signal flags and thresholds |
| `src/energytracker/storage.py` | Gas only: EIA storage weeks and the degree-day regression |
| `src/energytracker/hindcast.py` | Signal scoring |
| `src/energytracker/brief.py` | Desk brief text for any metric |
| `scripts/first_look.py` | Pull recent runs and summarise run-to-run changes |
| `results/` | Outputs of real runs |
| `docs/design.md` | Dashboard design and conventions |
| `docs/plan.md` | Build checklist |

## Quick start

```bash
pip install -e ".[dev,data]"
pytest
energytracker demo-brief                   # synthetic brief, shows the output shape
python scripts/first_look.py 2026-12-04 2026-12-09 2026-12-12 2026-12-17 results
```

## Conventions in the current ingest

- Daily mean: trapezoid over 6-hourly steps from 06Z to 06Z.
- Base 65 degF. Weights: Census 2023 metro population.
- Runs compared at 00Z only, because two of the three archives hold 00Z runs.

## Data and attribution

- Forecasts: ECMWF IFS ENS, ECMWF AIFS ENS and NOAA GEFS, processed to
  Icechunk Zarr by dynamical.org (https://dynamical.org/catalog/). Licensed
  CC BY 4.0; ECMWF data is also subject to the ECMWF Terms of Use.
- Metro population and coordinates: US Census Bureau (2023 population
  estimates, 2020 gazetteer).

## Known limits

- Population weights stand in for gas or load weights.
- 50 metros cover about 63% of US metro population.
- The wind power curve is generic, not fitted to any fleet.
- One winter of AI-ensemble history is a small sample.
- Weather-driven demand and renewable supply only. Outages, freeze-offs and
  fuel constraints are not modelled.
