# RULES_v2.md — Intraday Pullback Study, v2 (news gaps only)

**Status: FROZEN on 2026-12-19** with the commit titled `Freeze RULES v2`, before any 2023–2024 backtest result existed. RULES v1 is unchanged and is still tested and reported in full. v2 is a separate version with its own trade count.

## Why v2 exists

Published research finds that price moves driven by news tend to continue, while moves without news tend to reverse (see [`docs/background.md`](docs/background.md), section 2). v1 records headline counts but trades every qualifying gap. v2 tests the narrower version of the hypothesis: **only gaps with news.**

v2 was **not** designed from trade outcomes. The proxy backtest had no news data, so no v2 result has been seen on any date.

## The one change from v1

Everything in RULES v1 applies (universe, thesis inputs, entry, exits, size, costs, data, metrics, benchmarks, breakdowns, options overlay), except candidate selection:

- **v2 candidates:** stocks that pass every v1 rules-arm screen (|gap| ≥ 2.0%, pre-market dollar volume ≥ $2M, pre-market relative volume ≥ 2.0) **and** have at least one headline for that stock between the prior 16:00 close and 08:44 ET (Benzinga, via Alpaca). The news filter is applied **before** ranking; the top 10 by pre-market relative volume are kept.
- If the news lookup fails for a stock, that stock is excluded from v2 that day, and the failure is counted and reported.
- Logged as arm `rules_news`, with its own limit of 5 trades a day. A stock can appear in both v1 and v2 on the same day; each version counts its own trade.

## Evaluation dates

- **Backtest:** 2023-01-03 to 2024-12-31 only. The proxy months (2025-01 to 2025-06) are left out, so v2 is judged entirely on dates where nothing about this study has been examined.
- **Out-of-sample:** 2025-07-01 to 2026-11-30, run once, only after the v2 backtest report is committed. Shared with v1's out-of-sample run.
- **Forward test:** 2026-12-28 to 2027-02-05, alongside v1.

## What counts as evidence

The same bar as v1, applied in full:

1. expectancy after costs above zero, with the **by-day** 95% bootstrap interval above zero,
2. a positive median trade,
3. beating random-time entry on the same candidates (time-matched), and
4. holding again on the out-of-sample period, then in the forward test.

v1 and v2 are two versions of one hypothesis, so the write-up reports both, side by side, and notes that two versions were tested.
