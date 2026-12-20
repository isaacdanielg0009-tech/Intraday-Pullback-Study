# Checking the "trigger beats random timing" lead

Run Dec 19, 2026, on the same in-sample proxy data as [the proxy backtest](backtest_proxy_insample_v1.md) (2025-01-02 to 2025-06-30, 212 trades). In-sample only. These checks test one lead from that report; they don't change RULES v1. Code: [`research/trigger_check.py`](../research/trigger_check.py). Data: [`trigger_check_v1.json`](trigger_check_v1.json).

**The lead:** entering the candidates at the pullback signal averaged −0.04% a trade, against −0.19% when entering the same stocks at random minutes, and only 2.3% of random-timing runs did as well (p = 0.023).

**Verdict: not an edge.** The code is clean, but the lead comes from a handful of trades, shrinks when time of day is matched, and isn't distinguishable from zero once trades on the same day are treated as related. The strategy also still loses money after costs.

## 1. Look-ahead audit: passed

Every one of the 212 signals was recomputed twice: once with all later bars deleted, and once with later bars replaced by nonsense prices. **0 of 212 changed.** The signals use only data available at the time, so the result is not a coding error.

## 2. Exhaustive timing comparison

Instead of 1,000 random draws, each trade was compared with entering the same stock, same direction, at **every** other minute from 10:00 to 10:44.

| | Per trade |
|---|---|
| Strategy | −0.04% |
| Average of all other entry minutes | −0.20% |
| Advantage | +0.16% |
| 95% CI, resampling whole days | **−0.02% to +0.36%** (includes zero) |
| Share of trades that beat their own average | **48%** |
| Median advantage | **−0.004%** |
| Advantage without the 10 best trades (of 212) | **−0.01%** |

The original p = 0.023 treated every trade as independent. Trades on the same day share the same market moves, so they aren't independent. Resampling whole days, the interval includes zero.

The median trade did no better than random timing. The whole advantage comes from about 10 large winners; remove them and it's gone. A few big outliers carrying the average is the classic way a backtest baits you.

## 3. Time-matched comparison

Entries at 10:00–10:04 average −0.06%, and the middle of the window averages about −0.25%. The strategy's signals are bunched early (68% fire before 10:15), so part of its "advantage" is just *when* it trades, not *how*. Comparing each trade only with entries within 5 minutes of its signal:

| | Per trade |
|---|---|
| Advantage, time-matched | +0.09% |
| 95% CI, by day | −0.001% to +0.18% |

The advantage roughly halves and sits right at zero.

## 4. Placebo triggers

On all candidates (not only those that signaled):

| Entry rule | Trades | Mean per trade |
|---|---|---|
| Real rule (on its own trades) | 212 | −0.04% |
| Simple VWAP touch after the leg, without the close or volume conditions | 347 | −0.03% |
| First close on the *wrong* side of VWAP | 263 | −0.06% |
| Enter at 10:00, no trigger | 1,042 | −0.10% |

The real rule does no better than a bare touch of VWAP. The "close holds the side" and volume conditions added nothing here.

## 5. Stability

| Group | Trades | Advantage | 95% CI by day |
|---|---|---|---|
| Jan 2 – Mar 20 | 114 | +0.16% | −0.11% to +0.48% |
| Mar 21 – Jun 30 | 98 | +0.16% | −0.06% to +0.39% |
| Long | 103 | +0.06% | −0.15% to +0.27% |
| Short | 109 | +0.26% | −0.02% to +0.57% |

The advantage has the same sign in both halves, which is the one point in its favor. Neither half is significant on its own, and it comes mostly from shorts.

## What would count as real evidence

The strategy itself has to make money, not just lose less than random. In the full backtest (2023–2025, real universe with delisted stocks, pre-market filters, news), that means:

1. expectancy after costs above zero, with the **by-day** 95% interval above zero,
2. a median trade that also beats random timing, not only the average,
3. a time-matched advantage whose by-day interval is above zero, and
4. the same results once on the sealed out-of-sample period, then in the forward test.

None of these are met yet. The by-day interval for the strategy's own expectancy in the proxy is −0.30% to +0.23%.

## What this data does suggest

The candidates drifted *against* their gap direction at almost every entry minute (−0.20% a trade on average), which matches published research that plain gaps tend to fade. That is not a finding of this study. A gap-fade strategy would be a new, separately pre-registered version, tested only on data it was not designed on.
