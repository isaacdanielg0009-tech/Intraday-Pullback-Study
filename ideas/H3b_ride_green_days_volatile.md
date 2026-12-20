# Idea H3b: H3 on the most volatile stocks

Written and committed **before** any test, on 2026-12-19, and before the survivorship-free daily data it will use has been downloaded. Side idea; one test, run once; the result is reported whatever it is.

## Why not the local stock list

The local ~170-stock list was chosen in 2026, so its most volatile names are stocks already known to have soared. Testing there would be survivorship bias, so H3b is tested only on the full daily data from the main backtest download, which includes delisted stocks.

## Rule

- **Universe each day:** the RULES v1 universe (U.S. common stocks, prior close ≥ $10, 20-day average dollar volume ≥ $50M, ≥ 60 sessions), including stocks later delisted.
- **Most volatile:** the 20 stocks with the highest 14-day ATR as a % of price, as of the close of the signal day.
- **Signal:** one of those 20 has a green day (close above its prior close).
- **Entry:** buy it at the next session's close.
- **Exit:** sell at the close of its first red day, or at the close of the session before a big-event day, or if the stock stops trading (at its last close).
- **Stay out:** no entry if the entry day or the next session is an FOMC decision, CPI or jobs-report day (official Fed and BLS calendars).
- **Costs:** 5 bps slippage each side (volatile stocks have wider spreads than SPY).
- **Account view:** capital split equally across the positions open each day.

## Benchmarks

1. Equal-weight buy-and-hold of the same daily top-20 volatile list (rebalanced daily, same costs on changes). This is the key one: volatile stocks rise more in bull markets, so the rule must beat simply holding them.
2. SPY buy-and-hold.
3. Exposure-matched versions of both.

## Data and dates

2023-01-03 to 2025-06-30 (the main study's in-sample period). Dates after 2025-06-30 stay sealed.

## What would count

Per-trade mean after costs above zero with a by-day bootstrap interval above zero, a positive median trade, and an account return above benchmark 1 per day invested.

## Result (run once, 2026-12-20, on the survivorship-free daily data from the full backtest)

Event calendar: 79 FOMC, CPI and jobs-report days for 2023-01 to 2025-06, from the Federal Reserve's and BLS's published schedules. Code: [`research/h3b_test.py`](../research/h3b_test.py). Data: [`H3b_result.json`](H3b_result.json).

| | Value |
|---|---|
| Trades | 2,345 (average hold 1.65 sessions) |
| Win rate | 32.7% |
| Mean / median trade after costs | −0.26% / **−1.65%** |
| 95% CI, mean (by entry day) | −0.91% to +0.42% |
| Mean without the 10 best trades | −0.69% |
| Account (equal split across open positions) | **−83.0%**, max drawdown −86.3%, Sharpe −0.72 |
| Benchmark 1: hold the daily top-20 volatile list | −85.8%, max drawdown −89.4%, Sharpe −1.04 |
| SPY buy-and-hold | +62.2%, max drawdown −19.0%, Sharpe 1.29 |
| Per invested day: rule vs. benchmark 1's average day | −0.261% vs. −0.244% |

**H3b fails.** The typical trade lost 1.65%; a few huge winners (GME +179% in May 2024, SBET, FNUC) pulled the average up, and a few collapses (SBET −72%, Silvergate −58% in March 2023) pulled it down. The most volatile stocks were themselves a disaster to hold over this period (−86%), which is what published research on the "low-volatility anomaly" would predict. The green-day rule didn't rescue them. Idea closed.
