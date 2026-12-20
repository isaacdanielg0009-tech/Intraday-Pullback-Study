# Idea H4b: H4 with a searched stop and target, then one held-out test

Written and committed **before** any search, on 2026-12-19.

## Same as H4

SPY and QQQ; 30-minute opening range; the first 15-minute candle from 10:00 that closes outside it sets the direction; entry at the next 1-minute open; one trade per symbol per day; exit by 15:59 at the latest; 1 bp slippage each side; stop assumed first if both touch in one minute.

## What's searched

- **Stop** (distance from entry): 0.10%, 0.15%, 0.20%, 0.30%, or 25% or 50% of the opening range's width.
- **Target** (distance from entry): 0.20%, 0.30%, 0.50%, 0.75%, 1.00%, or none (hold to 15:59).
- 6 × 6 = **36 combinations**, one set of values used for both symbols.

## Procedure

1. **Search period:** 2024-12-02 to 2025-09-30. Pick the combination with the highest average per-trade result across SPY and QQQ (each needs at least 100 trades).
2. Commit the chosen combination and the full search table **before** step 3.
3. **Held-out period:** 2025-10-01 to 2026-05-29. Run the chosen combination once.

Caveat: the base H4 rule (stop at the range's far end, +0.2% target) has already been run on these dates. The held-out months are unseen for every new stop/target combination, but not for the entry signal itself.

## What would count (held-out period only)

Mean per trade after costs above zero for both SPY and QQQ, with a 95% bootstrap interval above zero for at least the pooled trades, and a positive median.

## Step 1 result: search period (2024-12-02 to 2025-09-30)

All 36 combinations had a negative average across SPY and QQQ (full table: [`H4b_search_table.json`](H4b_search_table.json)). **0 of 36 positive.** The best, chosen by the rule above:

- **Stop 25% of the opening range's width, target +1.00%**: SPY +0.021%, QQQ −0.023%, average −0.001% per trade (207 and 204 trades).

This choice is committed before the held-out run.

## Step 3 result: held-out period (2025-10-01 to 2026-05-29), run once

| | SPY | QQQ | Pooled |
|---|---|---|---|
| Trades | 165 | 158 | 323 |
| Win rate | 20.6% | 31.0% | 25.7% |
| Mean per trade | −0.009% | +0.046% | +0.018% |
| Median trade | −0.09% | −0.13% | −0.11% |
| 95% CI, mean | −0.047% to +0.033% | −0.012% to +0.109% | −0.017% to +0.054% |
| Sum of trades | −1.5% | +7.3% | +5.8% |

**H4b fails** the pre-set test: SPY is negative, the pooled interval includes zero, and the median trade is negative. The two symbols also swapped places: in the search period SPY was positive and QQQ negative, and in the held-out period it reversed. That flip is what noise looks like. Idea closed.
