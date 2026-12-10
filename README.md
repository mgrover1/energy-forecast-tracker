# hdd-revision-tracker

Tracks run-to-run changes in US heating degree days (HDD) across three
ensembles (ECMWF IFS ENS, ECMWF AIFS ENS, NOAA GEFS), turns them into a small
set of signals, and scores those signals with a hindcast.

**Status: draft scaffold.** The maths (HDD, revisions, CRPS, regimes, signals,
brief) is implemented and unit-tested on synthetic data. Nothing here has been
run against real forecast archives yet. Dataset locations in
`src/hddtracker/io.py` are unset on purpose.

## Ground rules

- Public data only. No employer data, code or hardware.
- Every number shown to anyone comes from a real run, never from the mock-ups.

## Layout

| Path | What |
|---|---|
| `src/hddtracker/hdd.py` | Degree days, weighting, gas-day handling |
| `src/hddtracker/revisions.py` | Fixed-window revisions, streaks, timing vs air mass |
| `src/hddtracker/verify.py` | CRPS, bias, spread-skill |
| `src/hddtracker/regimes.py` | Fixed weather regimes, member assignment |
| `src/hddtracker/signals.py` | The six signal flags and thresholds |
| `src/hddtracker/storage.py` | EIA storage weeks and the HDD regression |
| `src/hddtracker/hindcast.py` | Signal scoring |
| `src/hddtracker/brief.py` | Desk brief text |
| `src/hddtracker/io.py` | Dataset registry (unset) |
| `docs/design.md` | Dashboard design and conventions |
| `docs/plan.md` | Four-week build checklist |

## Quick start

```bash
pip install -e ".[dev]"
pytest
hddtracker demo-brief        # brief from built-in synthetic numbers
```

## Running the hindcast in the cloud

The forecast archives are large and live in public cloud buckets, so run the
hindcast next to the data. `Dockerfile` builds a job image and
`scripts/run_hindcast.sh` is the entry point. See `docs/plan.md` for sizing.

## Known limits

- Population-style weights stand in for gas weights until real ones are built.
- One winter of AI-ensemble history is a small sample.
- Demand only. Freeze-offs and other supply losses are not modelled.
