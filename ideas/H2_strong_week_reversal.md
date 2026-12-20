# Idea H2: a strong week is followed by a red day (SPY)

Written and committed **before** any test, on 2026-12-19. This is a side idea, separate from the main study and its frozen RULES v1. One test, run once; the result is reported whatever it is.

## Rule

- **Signal:** SPY's return over the prior 5 sessions (close 5 sessions ago to today's close) is **+2.0% or more**.
- **Trade A, overnight:** short SPY at today's close, cover at the next open.
- **Trade B, next day:** short SPY at the next open, cover at the next close.
- **Costs:** 1 bp slippage each side, plus 1 bp borrow on each short.
- **Benchmark:** the same trades on every day, signal or not. Does a strong week make the next session worse than a typical one?

## Data

SPY daily bars, 2023-10-30 to 2026-05-29 (the local development copy; no validation or sealed data). Nothing here has been used to test this idea before.

## What would count

- Mean after costs above zero, with a 95% bootstrap interval above zero, **and**
- signal days clearly worse for longs than all days.

Fewer than about 60 signal days is too few to conclude anything either way.
