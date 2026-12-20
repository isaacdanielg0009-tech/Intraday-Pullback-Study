# RULES.md — Intraday Pullback Study, v1

**Status: DRAFT.** These rules become frozen with the commit titled `Freeze RULES v1`, planned for Dec 27, 2026. After that commit, nothing in this file changes until the forward test ends after the Feb 5, 2027 session. Any change starts a separately labeled v2 with its own trade count, and both versions are reported.

This is a paper-trading research project. No real money is traded, and no signals are shared or sold.

## Hypothesis

A liquid U.S. stock that gaps at the open on real pre-market activity, then pulls back to its session VWAP between 10:00 and 10:45 a.m. ET, tends to continue in the direction of the gap over the next 75 minutes.

Null hypothesis: these entries do no better, after costs, than random entries in the same time window with the same exits.

All times are U.S. Eastern. "Prior close" means the last regular-session (16:00) close before the test day.

## 1. Universe

Recomputed each test day at 08:45, using only data available at that moment. There is no fixed ticker list.

A stock qualifies if all of these hold:

- U.S.-listed common stock or ADR on NYSE, NASDAQ or NYSE American, tradable on the test day. ETFs, ETNs, warrants, units, rights and preferred shares are excluded.
- Prior close of at least $10.00.
- Average daily dollar volume (close × volume) over the prior 20 sessions of at least $50 million.
- At least 60 sessions of trading history.

For the historical backtest, the same filter is applied on each historical date, using the asset list including delisted names (Alpaca `status=inactive`). This avoids testing only stocks that still exist today. Any known gaps in the delisted list are reported.

## 2. The 9:00 thesis

Written to `logs/thesis/YYYY-MM-DD.md` and committed to GitHub before 09:30. The commit time proves it was written before the open.

### Inputs (all measured from 04:00 to 08:59)

- **Gap %:** last pre-market trade at or before 08:59, compared with the prior close.
- **Pre-market dollar volume.**
- **Pre-market relative volume:** today's pre-market dollar volume ÷ its 20-day average for the same window.
- **Headline count** since the prior 16:00 (Benzinga feed via Alpaca), plus the top headline.
- **Market context:** SPY and QQQ pre-market gap %.

### Rules arm (automatic)

A stock is a candidate if:

- |gap| ≥ 2.0%,
- pre-market dollar volume ≥ $2 million, and
- pre-market relative volume ≥ 2.0.

Direction is the sign of the gap: up means long, down means short. Candidates are ranked by pre-market relative volume, and the top 10 are kept.

### Human arm (Isaac)

Up to 3 additional tickers from the universe, each with a direction and a one-line written reason. They must be added to the same thesis file before the 09:30 commit, and are tagged `arm: human`. Both arms are traded under the same entry and exit rules and reported separately. This tests whether human judgment adds anything over the automatic screen.

### Entry format, one per candidate

```
- ticker: XYZ
  arm: rules | human
  direction: long | short
  gap_pct: 3.4
  pm_dollar_vol: 8.2e6
  pm_rvol: 4.1
  headlines: 2
  top_headline: "..."
  reason: "..."   # human arm only
```

## 3. Entry (10:00–10:45)

Evaluated on completed 1-minute bars, using consolidated (SIP) data. VWAP is the session VWAP anchored at 09:30. ATR is the 14-day daily ATR as of the prior close.

### Long candidate

A signal fires on the first bar closing between 10:00 and 10:44 where all of these hold:

1. **Pullback touch:** the bar's low is at or below VWAP + 0.10 × ATR.
2. **Holds the side:** the bar closes above VWAP.
3. **Not broken:** no 1-minute bar since 09:30 has closed more than 0.50 × ATR below VWAP.
4. **Still active:** cumulative volume since 09:30 is at least 1.5× its 20-day average for the same time of day.

### Short candidate

The exact mirror: the bar's high is at or above VWAP − 0.10 × ATR, the bar closes below VWAP, and no bar has closed more than 0.50 × ATR above VWAP.

### Limits

- One trade per ticker per day.
- At most 5 trades per day per arm, taken in signal-time order (ties broken by pre-market relative volume).
- If no signal fires by the 10:44 bar, there is no trade for that candidate.

### Fill

Entry is at the **open of the next 1-minute bar** after the signal bar, never the best price of the signal bar, plus slippage (see Costs).

## 4. Exit

Set at entry, and never moved.

| Exit | Long | Short |
|---|---|---|
| Target | entry + 0.50 × ATR | entry − 0.50 × ATR |
| Stop | entry − 0.30 × ATR | entry + 0.30 × ATR |
| Time exit | open of the 12:00 bar | open of the 12:00 bar |

The target and stop are checked on each 1-minute bar's high and low. If both are touched in the same bar, the stop is assumed to have filled first (conservative). Stops that gap through fill at the bar's open. All exits are logged the same day in `logs/trades/YYYY-MM-DD.csv`.

## 5. Position size

A notional **$10,000 per trade**, fractional shares allowed, for every trade in both arms. Results are reported per trade in % and in $ on that fixed unit. Nothing compounds.

## 6. Costs

- **Slippage:** 5 basis points against the trade on entry and on exit, so 10 bps round trip.
- **Commission:** $0.
- **Shorts:** an extra 1 bp borrow cost per trade.

Every result is reported after costs. Results at 2× costs are also reported as a robustness check.

## 7. Data and timing

- **Source:** Alpaca market data (SIP consolidated historical and 15-minute-delayed bars, Benzinga news). The free plan delays SIP by 15 minutes.
- **Signal logging:** signals are computed from bars as they become available and committed within 20 minutes of the signal bar, before any exit is possible at the 12:00 time stop. The commit history shows each signal was recorded before its outcome was known.
- **Corrections:** a data error is fixed with a new, dated commit that explains the change. Logged trades are never deleted or edited after the fact.

## 8. Testing plan

### Historical backtest

- **In-sample:** 2023-01-03 to 2025-06-30.
- **Out-of-sample:** 2025-07-01 to 2026-11-30, run **once**, after the in-sample report is committed.

The v1 parameters above were set before any backtest and are not tuned. If in-sample results lead to a change, that change becomes v2, and v2 is judged only out-of-sample and in the forward test.

### Forward test

- 2026-12-28 to 2027-02-05, every NYSE trading day.

## 9. Metrics and benchmarks

Reported for the backtest (in-sample and out-of-sample separately) and the forward test, by arm:

- number of trades
- win rate
- average win and average loss
- expectancy per trade after costs, with a 95% bootstrap confidence interval (10,000 resamples)
- maximum drawdown of the cumulative per-trade P&L
- total return vs. holding SPY over the same dates

### Benchmarks

1. **SPY buy-and-hold** over the same dates.
2. **Random entry:** for each strategy trade, a random universe stock that day, a random minute from 10:00–10:44, a random direction, and the same exit rules and costs. Repeated 1,000 times. The p-value is the share of random runs with expectancy at or above the strategy's.
3. **Random time, same candidates:** the same thesis candidates and directions, entered at a random minute from 10:00–10:44. This isolates whether the pullback trigger adds anything beyond the 9:00 thesis.

### Reading the results

Every result is reported, including losing weeks, with the trade count next to every win rate. With fewer than about 100 trades, the confidence interval will be wide, and the write-up says so.
