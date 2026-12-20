# Idea H6: golden cross (50-day average crosses above the 200-day)

Written and committed **before** any test, on 2026-12-19, and before the survivorship-free daily data it uses has been downloaded.

## Rule

- **Universe:** RULES v1 universe each day (U.S. common stocks, ≥ $10, ≥ $50M average dollar volume, ≥ 200 sessions of history), including stocks later delisted.
- **Signal:** the 50-day simple moving average of closes crosses above the 200-day: below or equal yesterday, above today. The 50-day must have been below the 200-day for at least the prior 20 sessions (a cross "from a low point").
- **Entry:** the next session's open.
- **Holding periods, each reported:** (a) open to close of that day (the day-trade claim), (b) 5 sessions, (c) 20 sessions, exiting at the close.
- **Costs:** 5 bp each side.

## Benchmark

The same stocks, entered on random days with the same holding periods (1,000 runs). This shows whether the cross itself adds anything beyond holding stocks in a bull market.

## Data and dates

Signals from 2023-01-03 to 2025-06-30. Dates after 2025-06-30 stay sealed.

## What would count

For a holding period to count: mean after costs above zero, beating random-day entries in at least 95% of runs, with a positive median. Three holding periods are tested, so the result must hold for the one named before testing: **(c), 20 sessions.**
