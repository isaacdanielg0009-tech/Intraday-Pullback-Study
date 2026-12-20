# Feasibility check (blind), Dec 19, 2026

**Purpose:** before freezing the rules, check that they produce a usable number of trades. This check counted candidates and signals only. It computed **no outcomes**: no exits, no returns, no win rates. That keeps it from biasing the rules.

**Data:** a local copy of 1-minute regular-session bars for about 183 liquid stocks, 2024-12-31 to 2025-06-30 (123 trading days, all in the in-sample period). This is a smaller universe than the real filter, and per-stock pre-market data wasn't available, so:

- the gap was approximated by the 09:30 open vs. the prior close, and
- the pre-market volume tests were skipped.

Both make these counts **higher** than the real rules will produce. Script: [`research/feasibility.py`](../research/feasibility.py) (run with leg-first values 0, 0.25 and 0.5).

## Results

| Entry rule | Trades | Per day | Days with a trade | Signals 10:00–10:14 |
|---|---|---|---|---|
| Draft (no "leg first" rule) | 345 | 2.80 | 110 of 123 | 80% |
| Leg first 0.25 × ATR (**adopted**) | 211 | 1.72 | 92 of 123 | 68% |
| Leg first 0.50 × ATR | 68 | 0.55 | 48 of 123 | 53% |

## What changed because of this check

The draft entry fired on the first eligible bar (10:00) 80% of the time. That meant it mostly caught stocks that were already near VWAP, not stocks pulling back to it. The rules now require a move of at least 0.25 × ATR away from VWAP before the touch ("leg first"). The 0.25 level was picked as the middle option on trade count alone, to keep enough trades for a seven-week test. No outcomes were looked at.

## Expected forward-test size

With the pre-market filters on, the count should fall below 1.72 a day. A rough expectation is 30 to 45 rules-arm trades over the 27 forward-test days. That is enough for an honest early read, but the confidence interval will be wide, and the write-up will say so.
