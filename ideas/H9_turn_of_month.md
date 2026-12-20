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
