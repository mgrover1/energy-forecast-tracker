# energy-forecast-tracker

Tracks how weather-driven energy forecasts change from run to run, turns the
changes into a small set of signals, and scores those signals with a hindcast.

Live dashboard: https://mgrover1.github.io/energy-forecast-tracker/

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

- **Ingest:** runs on real data. Population-weighted HDD at 50 airport
  stations, 14 forecast days per 00Z run, all three ensembles.
- **Normals:** 1991-2020 daily HDD from station observations.
- **Verification:** 30 runs (27 Oct to 25 Nov 2026) scored against airport
  observations, raw and bias-corrected out of sample, with skill against the
  normal. See `results/FINDINGS.md`.
- **Dashboard:** static page in `site/`, published from the `gh-pages`
  branch and rebuilt daily at 13:23 UTC by `.github/workflows/daily-site.yml`.
  The verification panels are static until the scores are re-run.
- **Not built yet:** regimes on real fields, signal hindcast, gas or load
  weights, regions.

## Ground rules

- Public data only. No employer data, code or hardware.
- Every number shown to anyone comes from a real run, never from the mock-ups.

## Layout

| Path | What |
|---|---|
| `src/energytracker/ingest.py` | Read ensembles at stations, build HDD run tables |
| `src/energytracker/obs.py` | Airport observations on the same daily convention |
| `src/energytracker/climatology.py` | 1991-2020 normals |
| `src/energytracker/correction.py` | Lead-day bias correction |
| `src/energytracker/data/` | Metro stations and weights; normals |
| `src/energytracker/metrics.py` | Metric registry, wind power curve, net load |
| `src/energytracker/degree_days.py` | Degree days, weighting, gas-day handling |
| `src/energytracker/revisions.py` | Fixed-window revisions, streaks, timing vs air mass |
| `src/energytracker/verify.py` | CRPS, bias, spread-skill |
| `src/energytracker/regimes.py` | Fixed weather regimes, member assignment |
| `src/energytracker/signals.py` | The six signal flags and thresholds |
| `src/energytracker/storage.py` | Gas only: EIA storage weeks and the degree-day regression |
| `src/energytracker/hindcast.py` | Signal scoring |
| `src/energytracker/brief.py` | Desk brief text for any metric |
| `scripts/pull_runs.py` | Pull runs for one model, resumable |
| `scripts/daily_update.py` | Find the newest common run, pull, rebuild site data |
| `scripts/build_normals.py` | Build the station normals |
| `scripts/verify_runs.py` | Score pulled runs against observations |
| `scripts/skill_report.py` | Skill against the normal, with out-of-sample correction |
| `scripts/build_site.py` | Build `site/data.json` |
| `site/` | Static dashboard |
| `results/` | Outputs of real runs and findings |
| `docs/design.md` | Dashboard design and conventions |
| `docs/plan.md` | Build checklist |

## Quick start

```bash
pip install -e ".[dev,data]" duckdb
pytest
python scripts/daily_update.py runs results/verification_2026-10-27_2026-11-25.json results/skill_2026-10-27_2026-11-25.json
python -m http.server -d site   # then open http://localhost:8000
```

## Conventions in the current build

- Each metro is represented by its main airport station.
- Daily mean: trapezoid over 6-hourly values from 06Z to 06Z, for forecasts
  and observations alike.
- Base 65 degF. Weights: Census 2023 metro population.
- Runs compared at 00Z only, because two of the three archives hold 00Z runs.
- Dashboard values are bias-corrected by lead day, per model.
- The run-over-run window is forecast days 4 to 9 of the newest run.

## Data and attribution

- Forecasts: ECMWF IFS ENS, ECMWF AIFS ENS and NOAA GEFS, processed to
  Icechunk Zarr by dynamical.org (https://dynamical.org/catalog/). Licensed
  CC BY 4.0; ECMWF data is also subject to the ECMWF Terms of Use.
- Observations: ASOS/AWOS reports archived by the Iowa Environmental Mesonet,
  distributed as GeoParquet by dynamical.org.
- Metro population: US Census Bureau, 2023 estimates.

## Known limits

- Population weights stand in for gas or load weights.
- 50 metros cover about 63% of US metro population.
- The verification sample is one autumn month with no cold outbreak.
- The wind power curve is generic, not fitted to any fleet.
- Weather-driven demand and renewable supply only. Outages, freeze-offs and
  fuel constraints are not modelled.
