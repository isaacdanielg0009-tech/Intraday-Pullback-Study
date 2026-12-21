# RULES_v3.md — numbers-only cross-sectional model

**Status: FROZEN on 2026-12-20** with the commit titled `Freeze RULES v3`, before any 2016–2025 daily data for this model was downloaded. Blueprint with reasons and sources: the "Numbers-only stock model: blueprint (v3)" doc. v3 is a new hypothesis, separate from v1 and v2, with its own results.

## Question

Can a ranking built only from price, volume and calendar numbers predict which large U.S. stocks beat the others over the next 5 trading days, after costs, on years never used to build it? And does a group of event and calendar features (earnings, dividends, month-end, options expiration) add to price-only features?

## 1. Data

- Alpaca daily bars, **split- and dividend-adjusted** (total return), 2015-01-02 to 2025-06-30, for every U.S. common stock in Alpaca's asset list, **active and delisted** (same common-stock filter as RULES v1).
- Earnings dates: SEC EDGAR 8-K filings that list Item 2.02 (Results of Operations), matched to tickers through SEC's ticker-to-CIK map. Unmatched stocks get neutral event values; the share unmatched is reported.
- Dividend ex-dates: Alpaca corporate-actions history (cash dividends). Coverage is reported.
- Nothing after 2025-06-30 is read. 2025-07-01 to 2026-11-30 stays sealed.

## 2. Universe (rebuilt each day from data through that day's close)

The **500 stocks with the highest 20-day average dollar volume**, among stocks with a close of at least $5 and at least 252 sessions of history.

## 3. Features (computed at each day's close, then rank-normalized to [-1, 1] within the day)

Base group, features 1–12:

1. 1-day return. 2. 5-day return. 3. Return from 21 to 6 sessions back. 4. Return from 252 to 22 sessions back. 5. 5-day sum of close-to-open returns minus 5-day sum of open-to-close returns. 6. Close ÷ highest close of the last 252 sessions. 7. 21-day standard deviation of daily returns. 8. 60-day standard deviation of residuals from a regression of daily returns on SPY's. 9. Largest daily return of the last 21 sessions. 10. 60-day beta to SPY. 11. Log 20-day average dollar volume. 12. 20-day average of |daily return| ÷ dollar volume (Amihud).

Event and calendar group, features 13–21:

13. Trading days until the next predicted earnings date (last 8-K Item 2.02 filing date + 91 calendar days, rolled to a trading day; capped at 70). 14. Trading days since the last 8-K Item 2.02 filing (capped at 70). 15. Return from the close before the last earnings filing to the close one session after it, minus SPY's over the same days. 16. Trading days until the next predicted ex-dividend date (last ex-date + the median gap of the last four, rolled to a trading day; 70 if no regular dividend). 17. Trading days until month-end. 18. 1 if the month is March, June, September or December, else 0. 19. Trading days until the next monthly options expiration (3rd Friday). 20. Feature 4 × feature 18. 21. Feature 2 × feature 17.

Features 17–19 are identical across stocks on a day; they enter only raw (not rank-normalized) and through 20 and 21.

## 4. Label

Each stock's return from the **next session's open to the open 5 sessions after that**, minus the equal-weighted average of the same return across the day's universe. Trades are executed exactly this way (section 7), so overnight gaps are inside every tested return.

## 5. Models (two, both pre-registered)

- **Model A:** ridge regression on features 1–12.
- **Model B:** ridge regression on features 1–21.
- **Optional challenger:** gradient-boosted trees on features 1–21, used only if it beats Model B on the validation years (section 6), and then counted as a third tested model.

Training is walk-forward on a growing window, retrained every 3 calendar months, with a **5-session purge and 5-session embargo** between training and prediction blocks.

## 6. Data splits

| Stretch | Dates | Use |
|---|---|---|
| Design | 2016-01-04 to 2020-12-31 | Explore; tune within the budget below |
| Validation | 2021-01-04 to 2022-12-30 | Pick the final settings; commit them before the test |
| **Held-out test** | **2023-01-03 to 2025-06-30** | **Run once** |
| Sealed | 2025-07-01 to 2026-11-30 | One run, only if the held-out test passes |
| Forward | 2026-12-28 on | Paper trading |

The held-out years were examined by v1 for an intraday gap question, not for this model; no v3 feature or setting is chosen from them.

**Tuning budget: at most 10 configurations in total**, all logged with dates in `results/v3_tuning_log.md`: ridge strength, the optional gap guard (skip a buy when the open is more than 1.5 ATR from the prior close), and the trees' settings if used. Chosen by validation-period IC only.

## 7. Portfolio and costs

- Each day: buy the **top 10% of the ranking** (about 50 stocks), equal weight, at the next open; sell at the open 5 sessions later. Five overlapping tranches, one-fifth of capital each.
- Long-short (top 10% minus bottom 10%) is reported as the skill measure only.
- Costs: 5 bps each side; every result also at 2× costs.

## 8. Pass bar (held-out test, run once)

- **Model A passes** if its average daily IC has a t-statistic above 3 (resampling whole weeks) **and** its long-only top 10% beats the equal-weighted universe after costs with a weekly-resampled 95% interval above zero.
- **The event group adds value** if Model B's daily IC minus Model A's has a t-statistic above 2.24 (two comparisons, 2.5% each side) **and** Model B also passes the bar above.
- Reported for everything: IC by year, long-only and long-short returns, Sharpe, Sortino, maximum drawdown, results at 2× costs, the deflated Sharpe ratio for the number of configurations tried, and SPY over the same dates.

## 9. What can't change

After this commit: the data window, universe, features, label, models, splits, pass bar and costs. Any change is a new version (v4) judged only on the sealed period or forward data.
