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

**Status: draft scaffold.** The maths is implemented and unit-tested on
synthetic data. Nothing here has been run against real forecast archives yet.
Dataset locations in `src/energytracker/io.py` are unset on purpose.

## Ground rules

- Public data only. No employer data, code or hardware.
- Every number shown to anyone comes from a real run, never from the mock-ups.

## Layout

| Path | What |
|---|---|
| `src/energytracker/metrics.py` | Metric registry, wind power curve, net load |
| `src/energytracker/degree_days.py` | Degree days, weighting, gas-day handling |
| `src/energytracker/revisions.py` | Fixed-window revisions, streaks, timing vs air mass |
| `src/energytracker/verify.py` | CRPS, bias, spread-skill |
| `src/energytracker/regimes.py` | Fixed weather regimes, member assignment |
| `src/energytracker/signals.py` | The six signal flags and thresholds |
| `src/energytracker/storage.py` | Gas only: EIA storage weeks and the degree-day regression |
| `src/energytracker/hindcast.py` | Signal scoring |
| `src/energytracker/brief.py` | Desk brief text for any metric |
| `src/energytracker/io.py` | Dataset registry (unset) |
| `docs/design.md` | Dashboard design and conventions |
| `docs/plan.md` | Build checklist |

## Quick start

```bash
pip install -e ".[dev]"
pytest
energytracker demo-brief                   # synthetic heating degree day brief
energytracker demo-brief --metric wind_cf  # same shape, wind wording
```

## Running the hindcast in the cloud

The forecast archives are large and live in public cloud buckets, so run the
hindcast next to the data. `Dockerfile` builds a job image and
`scripts/run_hindcast.sh` is the entry point. See `docs/plan.md` for sizing.

## Known limits

- Population-style weights stand in for gas or load weights until real ones are built.
- The wind power curve is generic, not fitted to any fleet.
- One winter of AI-ensemble history is a small sample.
- Weather-driven demand and renewable supply only. Outages, freeze-offs and
  fuel constraints are not modelled.
