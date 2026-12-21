# Intraday Pullback Study

A pre-registered, paper-traded test of one hypothesis: liquid U.S. stocks that gap on real pre-market activity, then pull back to VWAP between 10:00 and 10:45 a.m. ET, tend to continue in the gap's direction.

This is a research project, not a trading service. No real money is traded, no signals are shared or sold, and no return claims are made. Every result is reported, including losses and rule changes, with dates.

## How the test stays honest

- **Rules first.** Every rule is written in [`RULES.md`](RULES.md) and frozen in one commit before the forward test. Changes create a new version with its own count.
- **Timestamped predictions.** Each morning's thesis is committed before the 9:30 open, and each signal is committed before its outcome is known. The Git history is the proof.
- **No deletions.** Logged trades are never removed or edited. Corrections are new, dated commits.
- **Real benchmarks.** Results are compared with holding SPY, and with random entries in the same window using the same exits. The random comparison shows whether the thesis adds anything beyond the time of day.
- **Statistics.** A bootstrap confidence interval for expectancy per trade, and a permutation p-value against random entries.

## Background and prior work

- [`docs/background.md`](docs/background.md) summarizes the research this study builds on: why plain gaps tend to fade, why news-driven moves tend to continue, and what options really cost to trade.
- [`results/feasibility_v1.md`](results/feasibility_v1.md) is a blind check, done before the freeze, that the rules produce enough trades. It counted signals only and looked at no outcomes.
- This study follows my earlier project, [Quant-Me Model 1.3.1](https://github.com/isaacdanielg0009-tech/Quant-Me) (Aug 2026). That model ranked Nasdaq-100 stocks at fixed morning checkpoints. Its validation found the earliest checkpoints (9:35–9:40) strongest, 10:00 weak, and the extra context features unhelpful, and it flagged incomplete free data. This study keeps its look-ahead safeguards (no data after the cutoff time can enter a decision) and its option-liquidity check, but changes three things: a rule-based universe that includes delisted stocks instead of today's Nasdaq-100 list, consolidated market data instead of Yahoo, and one pre-registered hypothesis instead of a ranking model.

## Layout

```
RULES.md            the frozen rules (v1)
RULES_v2.md         v2: the same rules, news gaps only (frozen before its test data existed)
RULES_v3.md         v3: a numbers-only daily ranking model, with an event and calendar group (frozen before its data existed)
docs/background.md  research the study builds on
CHANGELOG.md        every change to the project, dated
logs/human/         my own picks for the human arm, one file per day
logs/thesis/        9:00 thesis files, one per trading day
logs/signals/       10:00–10:45 signals, one file per day
logs/trades/        simulated entries and exits, one file per day
src/ips/            universe filter, 9:00 thesis, signal engine, exits and options overlay (backtest and metrics to come)
scripts/mac/        daily runner and schedule for the Mac
research/           the blind feasibility check
tests/              automated tests
results/            backtest and forward-test reports
```

## Running it

On the Mac, `scripts/mac/study_day.command` runs a full day: the thesis at 09:01 and the signal watcher from 10:14 until every trade has exited (about 12:25). `scripts/mac/install_schedule.command` starts it at 8:58 on weekdays; holidays are skipped. To add my own picks for the human arm, double-click `scripts/mac/add_picks.command`: before 09:30 the picks count for that day, after 09:30 for the next trading day, and they're committed to GitHub the moment they're saved. Log files dated before 2026-12-28 are pipeline tests and are not part of the results.

## Results so far

- **v1 fails** its full in-sample backtest (2023–mid-2025, 1,627 trades): −0.16% a trade after costs, 95% interval −0.24% to −0.07%, worse than random entries. [Report](results/backtest_insample_v1.md).
- **v2** can't be tested on 2023–2024 (no news history); its tests are Apr–Nov 2026 and the forward test. [Report](results/backtest_insample_v2.md).
- Side ideas H2–H8 are in [`ideas/`](ideas/), each pre-registered and reported.

## Backtest

- `research/proxy_backtest.py`: a quick in-sample run on a local data copy ([results](results/backtest_proxy_insample_v1.md)).
- `research/full_backtest.py`: the real in-sample backtest from Alpaca history, 2023-01-03 to 2025-06-30, with delisted stocks included. On the Mac, double-click `scripts/mac/run_backtest.command`; it resumes if stopped. The out-of-sample run is refused until the in-sample report is committed.

## Timeline

| Dates | Step |
|---|---|
| Dec 20–27, 2026 | Write and freeze the rules, build and dry-run the pipeline |
| Dec 28, 2026 – Feb 5, 2027 | Forward test, logged daily |
| Jan 6–20, 2027 | Historical backtest, with the out-of-sample period run once |
| Feb 6–10, 2027 | Final metrics and two-page write-up |

## Status

Rules v1 and v2 frozen on 2026-12-19. v2 trades only gaps with news, and is judged on 2023–2024, the out-of-sample period and the forward test. The full daily pipeline (thesis, signals, exits, options overlay) is built and tested; dry runs start Dec 21.

Run the tests with `pip install -r requirements.txt && pytest -q`.
