# Idea H9: turn of the month (SPY)

Written and committed **before** any test, on 2026-12-20, and before the 2016–2025 daily data it uses has been downloaded. Side idea; one test, run once; reported whatever it shows.

## Rule

- **In the market:** hold SPY from the close of the second-to-last trading day of each month (so the position is held through the last trading day) to the close of the third trading day of the next month. That is the four-day window studied by McConnell and Xu (2008): the last trading day plus the first three.
- **Otherwise:** in cash, earning 0.
- **Costs:** 1 bp slippage each side, one round trip per month.
- **Prices:** dividend-adjusted (total return).

## Benchmarks

1. SPY buy-and-hold over the same dates.
2. **Per day invested:** the window's average daily return vs. SPY's average daily return on all other days.
3. Risk: Sharpe, Sortino and maximum drawdown for both.

## Data and dates

SPY daily bars, dividend-adjusted, 2016-01-04 to 2025-06-30 (about 114 months). Dates after 2025-06-30 stay sealed.

## What would count

The window's average daily return above the other days' average, with a 95% bootstrap interval (resampling months) for the difference above zero. Higher Sharpe than buy-and-hold is reported but not required. Fewer than 100 months would be too few to conclude much; this has about 114.

## Result (run 2026-12-20, written up 2026-12-21): fails
113 months, 2016-01-05 to 2025-06-30 (SPY). Turn-of-month days averaged +0.059% a day vs +0.060% on other days: a difference of −0.001%, 95% CI −0.10% to +0.11%. No effect in this period.
Holding SPY only in the window: Sharpe 0.34, +24% total, max drawdown −10%. Buy and hold: Sharpe 0.84, +257%, max drawdown −34%.
Full numbers: `results/h9_turn_of_month.json`.

Note for v3: the month-end feature stays in RULES_v3 as frozen; this result is just one more reason not to expect much from it on its own.
