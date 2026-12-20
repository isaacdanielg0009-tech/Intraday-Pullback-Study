# Intraday Pullback Study

A pre-registered, paper-traded test of one hypothesis: liquid U.S. stocks that gap on real pre-market activity, then pull back to VWAP between 10:00 and 10:45 a.m. ET, tend to continue in the gap's direction.

This is a research project, not a trading service. No real money is traded, no signals are shared or sold, and no return claims are made. Every result is reported, including losses and rule changes, with dates.

## How the test stays honest

- **Rules first.** Every rule is written in [`RULES.md`](RULES.md) and frozen in one commit before the forward test. Changes create a new version with its own count.
- **Timestamped predictions.** Each morning's thesis is committed before the 9:30 open, and each signal is committed before its outcome is known. The Git history is the proof.
- **No deletions.** Logged trades are never removed or edited. Corrections are new, dated commits.
- **Real benchmarks.** Results are compared with holding SPY, and with random entries in the same window using the same exits. The random comparison shows whether the thesis adds anything beyond the time of day.
- **Statistics.** A bootstrap confidence interval for expectancy per trade, and a permutation p-value against random entries.

## Layout

```
RULES.md            the frozen rules (v1)
CHANGELOG.md        every change to the project, dated
logs/thesis/        9:00 thesis files, one per trading day
logs/signals/       10:00–10:45 signals, one file per day
logs/trades/        simulated entries and exits, one file per day
src/                scanner, signal engine, backtest and metrics (added Dec 20–27)
results/            backtest and forward-test reports
```

## Timeline

| Dates | Step |
|---|---|
| Dec 20–27, 2026 | Write and freeze the rules, build and dry-run the pipeline |
| Dec 28, 2026 – Feb 5, 2027 | Forward test, logged daily |
| Jan 6–20, 2027 | Historical backtest, with the out-of-sample period run once |
| Feb 6–10, 2027 | Final metrics and two-page write-up |

## Status

Rules drafted. Not yet frozen.
