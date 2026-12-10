# Build plan

About 30 hours over four weeks for the first metric (heating degree days),
then one more metric at a time.

## Week 1: pipeline (8 h)

- [ ] Confirm dataset locations, licences, archive depth, cycles per day; fill in `io.py`
- [ ] Check 500 hPa heights are available per member for all three ensembles
- [ ] Lock conventions in `docs/design.md`
- [ ] Build point weights (population, then gas-weighted) and region weights
- [ ] Ingest 2 m temperature at the metro points for IFS ENS, AIFS ENS, GEFS
- [ ] Run table per model: init time by valid day, members kept
- [ ] Sections 1, 3 and 5 of the dashboard from real data

## Week 2: verification and hindcast (8 h)

- [ ] Backfill winter 2025-26
- [ ] Observations at the same points (stations for recent weeks)
- [ ] CRPS vs climatology, bias and spread-skill by lead day, per model
- [ ] Storage regression and weekly out-of-sample estimate log
- [ ] Signal event table and `hindcast.score`
- [ ] Replace the starting thresholds with fitted ones

## Week 3: regimes (8 h)

- [ ] Reanalysis 500 hPa anomalies, winter months, area-weighted
- [ ] Fit three or four regimes once; name them; save the model
- [ ] Assign members per run; share table per model
- [ ] Metric value per regime; reliability of regime shares

## Week 4: regions and write-up (6 h)

- [ ] PJM, MISO, ERCOT first; then the other six
- [ ] Brief generator wired to real state
- [ ] One-page write-up: method, results, where it failed, limits

## Next metrics, in order

- [ ] Cooling degree days (same inputs, summer hindcast)
- [ ] Wind capacity factor for ERCOT, SPP and MISO (needs 100 m wind per member)
- [ ] Solar capacity factor for CAISO and ERCOT
- [ ] Net load, once a simple load model exists

## Cloud sizing notes

- Run in the same cloud region as the forecast archives to avoid slow reads.
- The heavy step is the backfill: about 150 days x 2 to 4 runs x 51 members
  per model, reading a few fields at ~50 points. Point extraction is cheap;
  the 500 hPa fields for regimes are the bulk.
- Start with one mid-size VM and the container in this repo. Move to a
  batch service only if a single VM takes more than a few hours.
