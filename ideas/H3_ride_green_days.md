# Idea H3: after a green day, buy and ride until a red day, staying out of big-event days (SPY)

Written and committed **before** any test, on 2026-12-19. Side idea, separate from the main study and RULES v1. One test, run once; the result is reported whatever it is.

## Rule

- **Green day:** SPY closes above the prior close.
- **Entry:** after a green day, buy SPY at the **next** session's close. (Buying at the green day's own close would need to know the close before it happens.)
- **Exit ("let it ride"):** sell at the close of the first red day after entry.
- **Stay out of big events:** no entry if the entry day or the following session is an FOMC decision, CPI, jobs report, PPI, retail sales or GDP/PCE day. If holding, sell at the close of the session before such a day.
- **Not in the rule:** earnings season and political or tariff news. They can't be defined mechanically from the data available, so the test can't include them.
- **Costs:** 1 bp slippage each side.

## Benchmarks

1. Buy and hold SPY over the same dates.
2. **Exposure-matched:** SPY's average daily return times the number of days the strategy was invested. That shows whether the timing adds anything beyond simply being in the market part of the time.

## Data

SPY daily bars, 2024-12-02 to 2026-05-29 (the local development copy; the event calendar starts Dec 2024). No validation or sealed data.

## What would count

Return per day invested clearly above SPY's average day, with a bootstrap interval on the per-trade mean above zero.
