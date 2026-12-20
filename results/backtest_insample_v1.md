# Full in-sample backtest, RULES v1

Run Dec 19–20, 2026, under the frozen RULES v1. In-sample dates: **2023-01-03 to 2025-06-30** (624 trading days). Universe rebuilt each day from Alpaca's asset list **including delisted stocks** (median 963 stocks a day). Pre-market gap, dollar volume and relative volume from consolidated 15-minute bars. Full data: [`backtest_insample_v1.json`](backtest_insample_v1.json) (every trade). Code: [`research/full_backtest.py`](../research/full_backtest.py).

## Verdict: v1 fails, clearly

The rule loses money after costs, its confidence interval is entirely below zero, and it does **worse** than entering at random.

## Results (after costs, fixed $10,000 per trade)

| Metric | Value |
|---|---|
| Trades | 1,627 (candidates on 623 of 624 days) |
| Win rate | 36.8% |
| Average win / average loss | +1.54% / −1.15% |
| **Expectancy per trade** | **−0.158%** |
| 95% CI, resampling whole days | **−0.238% to −0.073%** |
| Median trade | −0.65% |
| Without the 10 best / 10 worst trades | −0.208% / −0.128% |
| Expectancy before costs | −0.053% |
| Expectancy at 2× costs | −0.263% |
| Exits: target / stop / time | 390 / 927 / 310 |
| Summed per-trade P&L | −$25,723 on $10,000 units |

### Risk-adjusted (each day's trades share one capital unit; idle days earn 0)

| | v1 | SPY buy-and-hold |
|---|---|---|
| Sharpe (annualized) | −2.13 | 1.28 |
| Sortino | −3.09 | 1.93 |
| Total return | −62.5% | +61.6% |
| Max drawdown | −63.1% | −19.0% |

### Against the benchmarks

| Benchmark | Mean per trade | Share of 1,000 runs at or above v1 |
|---|---|---|
| Random stock, random direction, random minute 10:00–10:44 | −0.115% | 96.8% |
| Same candidates and direction, random minute | −0.125% | 89.8% |

Random entries with the same exits did **better** than v1 in most runs. The pullback trigger didn't just fail to add value; it picked slightly worse moments than chance.

## Stability

| Period | Trades | Expectancy | Win rate |
|---|---|---|---|
| 2023 | 617 | −0.199% | 35.7% |
| 2024 | 644 | −0.035% | 39.9% |
| 2025 (Jan–Jun) | 366 | −0.307% | 33.3% |

By half-year: −0.09%, −0.33%, +0.03%, −0.10%, −0.31%. Negative in 4 of 5, and the one positive half (+0.03%) is well inside noise.

## Breakdowns (pre-registered, RULES section 11)

| Group | Trades | Win rate | Expectancy |
|---|---|---|---|
| Gap 2–4% | 601 | 37.4% | −0.14% |
| Gap 4–8% | 603 | 36.0% | −0.17% |
| Gap over 8% | 423 | 37.1% | −0.17% |
| Long | 830 | 36.7% | −0.19% |
| Short | 797 | 36.9% | −0.12% |
| 10:00–10:14 | 1,231 | 36.6% | −0.14% |
| 10:15–10:29 | 246 | 34.6% | −0.21% |
| 10:30–10:44 | 150 | 42.0% | −0.22% |
| News vs. no news | — | — | **not available:** Alpaca's news history starts in April 2026, so every candidate shows zero headlines. The JSON labels them "no news"; that label means "no data", not "no news". |

No group is positive. The proxy's best-looking groups (gaps over 8%, signals after 10:30) don't hold up: −0.17% and −0.22% here.

## How this compares with the proxy

The proxy (Jan–Jun 2025, a fixed 2026 stock list, no pre-market data) showed −0.04% a trade and a lead over random timing. With the real universe, real pre-market screens and 2.5 years, the result is −0.16% a trade and no lead. The proxy's survivorship-biased list flattered it, as its report warned.

## What happens next

- **v1 is closed.** Under RULES v1, any change would be a new version judged only on new data.
- **Out-of-sample:** RULES v1 allows one out-of-sample run. With an in-sample result this clearly negative, running it would very likely confirm the failure; whether to spend it is the author's call, and the choice will be recorded here.
- **Forward test (Dec 28 – Feb 5):** still runs as planned, because it was pre-registered. It's now a check that the live pipeline matches the backtest, not a test with a realistic chance of reversing it.
- **v2** (news gaps only) can't be tested on these dates; see [`backtest_insample_v2.md`](backtest_insample_v2.md).

## Out-of-sample decision (2026-12-20)

**v1's out-of-sample run is skipped**, by the author's decision after this report, because the in-sample result is clearly negative (95% by-day interval entirely below zero, worse than random entries). The sealed period (2025-07-01 to 2026-11-30) stays unused by v1 and remains available for v2 (2026-04-01 to 2026-11-30, per Amendment 1) and any future pre-registered version.
