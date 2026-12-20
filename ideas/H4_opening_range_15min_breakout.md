# Idea H4: 30-minute opening range, 15-minute close breakout, +0.2% target

Written and committed **before** any test, on 2026-12-19. Side idea; one test, run once; reported whatever it shows.

## Rule (SPY and QQQ, each separately)

- **Opening range:** the high and low of 09:30–09:59.
- **Signal:** the first 15-minute candle from 10:00 on (10:00–10:14, 10:15–10:29, …, last one 15:30–15:44) that **closes** above the range high (go long) or below the range low (go short). One trade per symbol per day.
- **Entry:** the open of the next 1-minute bar after that candle closes.
- **Stop:** the opposite end of the opening range.
- **Target:** +0.2% from entry (−0.2% for shorts).
- **Otherwise:** exit at the 15:59 close.
- Stop and target checked on 1-minute highs and lows; if both touch in the same minute, assume the stop.
- **Costs:** 1 bp slippage each side.
- **Not included:** support and resistance levels, which have no mechanical definition yet.

## Benchmarks

- **Random direction:** same entry times and the same stop/target distances, but a coin-flip direction, 1,000 runs. Shows whether the breakout direction matters.
- **Break-even win rate:** given the average stop and target distances.

## Data

1-minute regular-session bars for SPY and QQQ, 2024-12-02 to 2026-05-29 (local development copy). No validation or sealed data.

## What would count

Mean per trade after costs above zero with a by-day bootstrap interval above zero, a win rate above break-even, and better than random direction in at least 95% of runs.
