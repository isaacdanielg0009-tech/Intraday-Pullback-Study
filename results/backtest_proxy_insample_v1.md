# In-sample proxy backtest, RULES v1

Run Dec 19, 2026, after the `Freeze RULES v1` commit. In-sample dates only: 2025-01-02 to 2025-06-30 (122 trading days). Nothing after 2025-06-30 was read. Full data: [`backtest_proxy_insample_v1.json`](backtest_proxy_insample_v1.json) (every trade). Code: [`research/proxy_backtest.py`](../research/proxy_backtest.py).

## Why "proxy"

This run used a local data copy, not the full rules universe. Four differences, all of which matter:

1. **Universe:** a fixed list of about 170 liquid stocks chosen in 2026, instead of the daily filter including delisted names. This is survivorship-biased: it favors stocks that went on to do well.
2. **Gap:** the 09:30 open vs. the prior close, instead of the 08:30–08:44 pre-market bar.
3. **Pre-market volume tests:** skipped, because there's no per-stock pre-market data. Candidates were ranked by gap size instead of pre-market relative volume.
4. **News:** not in this data, so the news breakdown is empty.

Only the rules arm exists in a backtest. The full backtest, run from Alpaca's historical data over 2023-01-03 to 2025-06-30, replaces this one.

## Results (after costs, fixed $10,000 per trade)

| Metric | Value |
|---|---|
| Trades | 212 |
| Win rate | 41.5% |
| Average win / average loss | +1.52% / −1.15% |
| **Expectancy per trade** | **−0.04%** |
| 95% bootstrap CI for expectancy | −0.25% to +0.18% (by day: −0.30% to +0.23%) |
| Expectancy at 2× costs | −0.15% |
| Total, summed per-trade P&L | −$911 (−9.1% of one $10,000 unit) |
| Maximum drawdown | −$2,594 |
| SPY buy-and-hold, same dates | +5.4% |
| Exits: target / stop / time | 50 / 102 / 60 |

### Against the benchmarks

| Benchmark | Mean per trade | Share of 1,000 random runs at or above the strategy |
|---|---|---|
| Random stock, random direction, random minute 10:00–10:44 | −0.12% | 10.2% (p = 0.10) |
| Same candidates and direction, random minute | −0.19% | 2.3% (p = 0.023) |

## What this says

- **No edge after costs.** Expectancy is slightly negative, and the confidence interval includes zero on both sides. The strategy lost to holding SPY.
- **The pullback trigger did better than random timing on the same stocks.** Entering the same candidates at random minutes averaged −0.19% a trade; the pullback rule averaged −0.04%. Only 2.3% of random-timing runs did as well. So the trigger may add something, but the candidates themselves drifted *against* the gap direction, which matches published research that plain gaps tend to fade.
- **Two comparisons were run.** A p-value of 0.023 on one of two tests is weaker evidence than it looks, and this is a survivorship-biased proxy. It is a lead to check in the full backtest, not a finding.
- **Follow-up ([trigger_check_v1.md](trigger_check_v1.md)):** the p = 0.023 treated trades as independent. Resampling whole days, the advantage over random timing has a 95% interval of −0.02% to +0.36%; the median trade shows no advantage; and the 10 best of 212 trades account for all of it. The lead does not hold up.
- **Breakdowns are descriptive only.** Gaps over 8% (+0.61%, 40 trades) and signals after 10:30 (+0.24%, 26 trades) look better, but these are small groups, picked from several. Under the frozen rules they can't be used to change v1; any rule built on them would be a v2, tested only on new data.
- **By month**, results were negative January–March, positive April–May (around the April 2025 tariff selloff and rebound), and flat in June.

## Breakdowns (pre-registered in RULES section 11)

| Group | Trades | Win rate | Expectancy |
|---|---|---|---|
| Gap 2–4% | 84 | 40.5% | −0.21% |
| Gap 4–8% | 88 | 39.8% | −0.18% |
| Gap over 8% | 40 | 47.5% | +0.61% |
| Long | 103 | 44.7% | −0.09% |
| Short | 109 | 38.5% | −0.003% |
| 10:00–10:14 | 144 | 38.9% | −0.09% |
| 10:15–10:29 | 42 | 42.9% | −0.06% |
| 10:30–10:44 | 26 | 53.8% | +0.24% |
| News | — | — | not available in this data |
