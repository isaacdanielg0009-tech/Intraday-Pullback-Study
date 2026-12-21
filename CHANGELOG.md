# Changelog

## 2026-12-19
- Created the repository with a draft of `RULES.md` v1, the README and `.gitignore`.
- Rules are a draft until the `Freeze RULES v1` commit, planned for 2026-12-27.
- Added "leg first" to the entry rule (a move of at least 0.25 × ATR away from VWAP before the pullback touch), after a blind count showed the draft rule mostly fired at 10:00 on stocks already sitting at VWAP. Chosen on trade count only; no outcomes were computed. See `results/feasibility_v1.md`.
- Moved the 9:00 thesis window to 04:00–08:44 to match the free data plan's 15-minute delay.
- Added RULES section 10 (options overlay, secondary) and section 11 (pre-registered breakdowns).
- Added `docs/background.md` and credited Quant-Me Model 1.3.1 as prior work.
- Added the universe filter, pre-market features and 9:00 thesis writer (`src/ips/`), with tests.
- Added the signal engine, exit logic, options overlay and Mac schedule. Logs dated before 2026-12-28 are pipeline tests.
- **Froze RULES v1** (moved up from Dec 27), before any trade outcome was computed.
- Ran the in-sample proxy backtest on local data (results/backtest_proxy_insample_v1.md): −0.04% per trade after costs, CI −0.25% to +0.18%.
- Added `scripts/mac/add_picks.command` for entering human-arm picks.
- Added the full in-sample backtest (`research/full_backtest.py`, `src/ips/history.py`) and its Mac runner.
- Checked the proxy's timing lead (results/trigger_check_v1.md): no look-ahead, but not significant by day, carried by 10 of 212 trades. Added a by-day bootstrap interval to the metrics.
- Exploratory gap-fade analysis on the proxy design months (results/fade_explore_v1.md): gaps fade on average, but no fade trade survives costs; 30 looks recorded.
- **Froze RULES v2** (news gaps only; arm `rules_news`), before any 2023–2024 data was downloaded. The thesis, signal engine and full backtest now run v1 and v2 side by side.
- RULES v2 Amendment 1: Alpaca news history starts 2026-04, so v2 can't be backtested on 2023–2024. v2 is judged on 2026-04-01 to 2026-11-30 (out-of-sample, once) and the forward test. Made before any v2 result existed.
- Added H8 (5-cent race) downloader and runner, `scripts/mac/run_h8.command`.

## 2026-12-20
- Full in-sample backtest finished: v1 fails (−0.158% a trade, by-day CI −0.238% to −0.073%, 1,627 trades). v2 not testable on 2023–2024. Reports committed.
- Added H6 (golden cross) runner; `scripts/mac/run_h6_h8.command` runs H6 then H8.
- Decision: skip v1's out-of-sample run (in-sample clearly negative); recorded in results/backtest_insample_v1.md.
- **Froze RULES v3** (numbers-only cross-sectional model, base + event/calendar groups), before downloading its 2015–2025 data.
- Added the v3 data downloader (dividend-adjusted daily bars 2015–2025, dividends, SEC earnings dates), the H9 test, and `scripts/mac/run_tonight.command` (H6, H8, v3 download, H9).
