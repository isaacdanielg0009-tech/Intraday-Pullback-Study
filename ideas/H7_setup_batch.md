# Idea batch H7: four intraday setups from a strategy summary, SPY and QQQ

Written and committed **before** any test, on 2026-12-19. One run, reported whatever it shows. Four strategies are tested together, so each must clear a stricter bar (Bonferroni: 0.05 / 4 → **98.75%** bootstrap interval above zero).

Common to all: 1-minute regular-session bars, SPY and QQQ, 2024-12-02 to 2026-05-29 (local development copy; no validation or sealed data). Entries at the next 1-minute bar's open after a signal. Stops and targets checked on 1-minute highs and lows; stop assumed first if both touch in one minute. 1 bp slippage each side. Session VWAP from 09:30, using (high+low+close)/3. Relative volume (RVOL) = cumulative volume since 09:30 ÷ its 20-day average at the same minute. Exit by 15:55 at the latest.

Not testable here: NYSE TICK, sector breadth, VIX regime switching (no data).

## S1: Opening range breakout with volume

- Range: high and low of 09:30–09:44.
- Signal: the first 5-minute candle closing outside the range, from 09:45 to 10:55, with RVOL ≥ 1.2 at that candle's close. One per symbol per day.
- Stop: the range midpoint. Target: 2× the stop distance.

## S2: Midday trend continuation

- Morning trend: the sign of 11:00 price vs. the 09:30 open, if the move is at least 0.3%.
- Signal: from 11:00 to 13:30, the first 1-minute bar whose low (uptrend) or high (downtrend) touches VWAP and that closes back on the trend side. One per symbol per day.
- Stop: 0.25%. Target: 0.50%. Time stop: 45 minutes.

## S3: VWAP standard-deviation mean reversion

- Bands: VWAP ± 2 volume-weighted standard deviations of typical price since 09:30.
- Signal: from 10:00 to 15:00, a 1-minute close outside a band. Fade it (short above the upper band, buy below the lower).
- Target: VWAP at the signal time. Stop: 3 standard deviations from VWAP. Time stop: 60 minutes. At most 2 per symbol per day, the second only after the first exits.

## S4: Failed breakout (liquidity sweep) of the prior day's high or low

- Sweep: from 09:45 to 15:00, a bar trades above the prior session's high (or below its low).
- Signal: within the next 2 bars, a close back inside the prior day's range. Trade back into the range (short after a failed high, long after a failed low).
- Stop: the sweep's extreme. Target: 2× the stop distance. One per symbol per day.

## Reported for each

Trades, win rate, mean and median after costs, sum, and the 98.75% bootstrap interval for SPY, QQQ and both pooled, plus a random-direction benchmark (same entry times and exits, coin-flip direction, 1,000 runs).

## What would count

Pooled mean after costs with the 98.75% interval above zero, a positive median, and beating random direction in at least 98.75% of runs.

## Result (run once, 2026-12-19, after the commit above)

Pooled SPY + QQQ, after costs:

| Setup | Trades | Win rate | Mean | Median | 98.75% CI | Beat random direction |
|---|---|---|---|---|---|---|
| S1 ORB + volume | 199 | 38% | +0.02% | −0.21% | −0.08% to +0.13% | 98.2% of runs |
| S2 Midday continuation | 252 | 45% | −0.03% | −0.03% | −0.06% to +0.01% | 39% |
| S3 VWAP 2-SD fade | 1,229 | 28% | −0.02% | −0.07% | **−0.03% to −0.01%** | 56% |
| S4 Failed breakout | 471 | 35% | −0.02% | −0.08% | −0.05% to +0.02% | 70% |

By symbol: S1 SPY +0.007% (105), QQQ +0.037% (94); S4 SPY −0.044%, QQQ +0.012%.

**All four fail.** S3 loses with an interval entirely below zero. S1 comes closest: its breakout direction beat a coin flip in 98.2% of runs (just short of the 98.75% bar), but the typical trade lost 0.21%, and the interval includes zero. With H4 and H4b, opening-range breakouts on these dates have now been looked at three times, so that near miss counts for even less. Batch closed.
