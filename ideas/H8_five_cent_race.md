# Idea H8: at certain moments, is SPY's next 5 cents predictable?

Written and committed **before** any data was downloaded or examined, on 2026-12-19.

## Question

At specific, mechanically defined moments, does SPY move **+5¢ before −5¢** in the predicted direction more often than a coin flip, and often enough to pay for a 5¢ option scalp?

## Break-even bar

A 1-day SPY option scalp of +$0.04 / −$0.04 on a $6 contract with $1.32 in fees, filled at the mid, needs about **66.5%** wins to break even (more with real bid/ask fills). The 5¢ race on SPY shares is the underlying version of that trade at delta ≈ 0.5–0.8.

## Events (all from completed 1-minute regular-session bars; decision time t0 = the bar's close)

- **E1, VWAP pullback in the day's trend:** the bar's low ≤ session VWAP ≤ its high, and it closes on the same side of VWAP as the day's trend (close vs. the 09:30 open). Predicted direction: the trend.
- **E2, momentum candle:** the bar's range ≥ 2× the average 1-minute range so far that day, and its body ≥ 70% of its range. Predicted direction: the body's direction (continuation).
- **E3, prior-day level touch:** the first bar of the day to trade at or above the prior session's high (predict down: rejection) or at or below its low (predict up: bounce).
- **E0, baseline:** 10 random minutes a day, random direction. Should come out near 50%.

From 10:00 to 15:30, at most 10 events per type per day, the first ones in time.

## Outcome

From the first trade at or after t0 (price P0), using SPY consolidated trades (Alpaca SIP; excluding odd-lot, average-price, out-of-sequence and extended-hours trades): which comes first within 5 minutes, a trade at P0 + 5¢ in the predicted direction (win) or at P0 − 5¢ (loss)? If neither, it's reported as "unresolved" and counted separately.

## Data

SPY trades in the 5 minutes after each event, 2026-01-02 to 2026-05-29 (events found from the local 1-minute development copy; no validation or sealed data).

## What would count

Three event types are tested, so each uses a **98.33%** confidence interval (Bonferroni, 0.05 / 3), via the Wilson interval on resolved races.

- **Predictable:** the lower bound is above 50%.
- **Tradeable as a 5¢ option scalp:** the lower bound is at or above **66.5%**.

## Result (run 2026-12-20, written up 2026-12-21): fails
102 days, 2026-01-02 to 2026-05-29. The "up 5 cents first" share was a coin flip for every event:
- E0 (any bar): 50.8% of 1,020 races, 98.33% CI 47.0% to 54.5%.
- E1: 50.8% of 715, CI 46.3% to 55.2%. E2: 47.5% of 236, CI 39.8% to 55.2%. E3: 33.3% of 33, CI 17.5% to 54.1%.
None clears the break-even bar, so a 5-cent scalp is not tradeable on this evidence. Full numbers: `results/h8_five_cent_race.json`.
