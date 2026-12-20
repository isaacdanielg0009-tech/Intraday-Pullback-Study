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

## Result (run once, 2026-12-19, after the commit above)

| | Value |
|---|---|
| Trades | 56 (average hold 2.2 days; invested 33% of days) |
| Mean trade / median trade | +0.21% / +0.01% |
| Win rate | 50% |
| 95% CI, mean trade | −0.17% to +0.66% |
| Strategy total | +12.0% |
| SPY buy-and-hold | +25.3% |
| SPY exposure-matched (same number of days invested) | +8.4% |
| Return per invested day: strategy vs. SPY's average day | 0.094% vs. 0.067% |

**H3 doesn't pass.** It made about half of buy-and-hold while invested a third of the time, slightly better per day invested than SPY's average day. But with 56 trades, a median trade near zero and an interval that includes zero, that difference can't be told apart from luck. Event calendar caveat: GDP/PCE dates were only available from mid-2026, so those days weren't excluded earlier. Idea closed unless tested again on new data.

### Risk-adjusted view (added 2026-12-19, same trades; not a new test)

| | H3 | SPY buy-and-hold |
|---|---|---|
| Sharpe (annualized) | 0.99 | 0.95 |
| Sortino | 1.36 | 1.42 |
| Total return | +12.0% | +25.3% |
| Max drawdown | −9.1% | −19.0% |

Per unit of risk, H3 was about the same as holding SPY: half the return with half the worst drop. That's a lower-risk way to be in the market, not an edge.
