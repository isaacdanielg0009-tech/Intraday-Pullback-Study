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

## Result (run once, 2026-12-19, after the commit above)

107 signal days. After costs, per trade:

| Trade | Mean | Median | Win rate | 95% CI |
|---|---|---|---|---|
| A: short overnight after a strong week | −0.04% | −0.07% | 39% | −0.15% to +0.06% |
| A on every day (benchmark) | −0.08% | −0.12% | 36% | −0.13% to −0.03% |
| B: short the next day after a strong week | −0.09% | −0.08% | 43% | −0.20% to +0.01% |
| B on every day (benchmark) | −0.07% | −0.10% | 43% | −0.14% to −0.01% |

**H2 fails.** Both trades lose money. After a strong week, SPY's next overnight rose a little *less* than usual, but still rose, so shorting it still lost. The next trading day was no weaker than a typical day. Shorting SPY on any random night lost money over this period, which matches the research that most market gains come overnight. Caveat: 2023–2026 was a strong bull market, and consecutive signal days overlap, so the true sample is smaller than 107. Idea closed.
