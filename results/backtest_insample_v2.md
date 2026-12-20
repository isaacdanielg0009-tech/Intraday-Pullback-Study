# Backtest, RULES v2 (news gaps only): not testable on 2023–2024

The full backtest computed v2 alongside v1 for 2023-01-03 to 2024-12-31 (502 trading days). **v2 had zero candidates and zero trades on every day**, because Alpaca's news history begins in April 2026, so no stock had any headline. This was found on the first night of the run, and v2 was amended before any v2 result existed ([RULES_v2.md, Amendment 1](../RULES_v2.md)).

v2's historical test is therefore its out-of-sample run on **2026-04-01 to 2026-11-30**, where news exists, run once, plus the forward test from 2026-12-28. Data: [`backtest_insample_v2.json`](backtest_insample_v2.json) (zero trades, kept for the record).
