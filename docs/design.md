# Design

## Question the tool answers

How much did the 15-day heating demand outlook change since the last run, is
the change real, and what would confirm or kill it?

## Dashboard sections, top to bottom

1. **Decision strip.** Direction, confidence, change vs consensus, next run,
   upgrade and drop levels.
2. **Signals.** Each shown as value against threshold. Only failing ones are
   listed in the brief.
3. **Change by forecast day.** HDD change vs the prior run, per model.
4. **Run over run.** One plot, toggles for metric (15-day, week 2, regime
   share) and model. Ensemble spread as boxes, median line, change per run
   underneath.
5. **Run-trend grid.** Init time by valid day, colour is HDD per day vs
   normal. Model toggle and colour scale.
6. **Regimes.** Member share per fixed regime, physics against AI, HDD value
   of each regime.
7. **Power regions.** HDD, departure from normal, change per model.

Visual rules: blue means colder and orange means warmer everywhere; models are
told apart by line style or label. Minimal text. Every plot carries init
time, valid window and units.

## Signals

| Signal | Definition | Starting threshold |
|---|---|---|
| Persistence | Same-sign revisions in a row | 3 runs |
| Size | Revision divided by typical run-to-run change (SD of last 20) | 1.0 |
| Agreement | Models sharing the lead model's sign | 2 of 3 |
| Regime shift | Change in cold-regime member share | 10 points |
| Week 2 share | Share of the change after day 7 | 60% |
| Air mass share | Share of the change not explained by a whole-day shift | 50% |

Fewer than two firing means "no change worth acting on". Thresholds are
guesses until the hindcast replaces them.

## Conventions to lock before building

- Base 65 degF.
- Daily mean: (Tmax + Tmin) / 2 or mean of steps. Pick one and keep it.
- Calendar day or gas day (15Z start). Storage work needs gas days.
- Normals period, for example 1991 to 2020.
- Weights: population first, gas-weighted next. Regions by load.
- Revisions are always measured over a fixed valid window.
- Regimes are fitted once on reanalysis and never re-fitted. Physics and AI
  members are projected onto the same regimes. Members that fit none are
  left unassigned.

## Hindcast

- Period: winter 2025-26, the first full winter with the AI ensemble.
- Event: one row per lead-model run with signals, revision and, once known,
  observed minus forecast HDD for the window.
- Scores: hit rate and mean absolute error when two or more signals fire,
  against all runs as the baseline; hit rate per signal.
- Also: skill by lead day (CRPS vs climatology, bias, spread-skill) for each
  model, and the weekly storage regression with its out-of-sample miss.

## Known limits

- One winter is a small sample.
- The AI ensemble starts from the physics system's analysis, so the two are
  not independent, least of all early in the forecast.
- Demand only. Supply losses in severe cold are outside the model.
- No market data yet: "vs consensus" needs a consensus source.
