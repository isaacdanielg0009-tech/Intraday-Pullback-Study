# Background: what existing research says about this setup

Notes gathered Dec 19, 2026, before the rules were frozen. They explain why the rules look the way they do. None of the rules were chosen by looking at trade outcomes.

## 1. Gaps on their own tend to fade

Large studies of daily U.S. stock data find that, on average, overnight gaps partly reverse during the next session: stocks that gap up give back some of the move, and stocks that gap down recover some. The reversal is strongest in small, illiquid stocks and in high-uncertainty markets ([Turku thesis, 2011–2024 data](https://www.utupub.fi/bitstreams/88057d2a-1ee8-4c05-9592-c535a21b502c/download)).

**What this means for the study:** "buy every gap up" is not expected to work. The hypothesis depends on the other filters below, and the liquidity floor ($10 price, $50M a day) keeps out the stocks where the fade is strongest.

## 2. News-driven moves tend to continue

Research that separates price moves with news from moves without news finds that news-driven moves tend to continue, while moves without news tend to reverse ([news momentum paper, SSRN 2667658](https://www1.villanova.edu/dam/villanova/VSB/assets/marc/marc2018/SSRN-id2667658.pdf)). A related line of work finds that overnight returns are mostly driven by news, while intraday returns are mostly driven by trading ([Barardehi, Bogousslavsky and Muravyev](https://experts.illinois.edu/en/publications/what-drives-momentum-and-reversal-evidence-from-day-and-night-sig/)).

**What this means for the study:** the thesis records headline counts, and "news vs. no news" is a pre-registered breakdown (RULES section 11). If the setup works, it should work better on gaps with news.

## 3. "Stocks in play" with unusual volume

The closest published result to this study tests a 5-minute opening-range breakout on the 20 U.S. stocks with the highest opening relative volume each day, from 2016 to 2023. Restricting to these "stocks in play" helped a lot, even after costs ([Zarattini, Barbon and Aziz, SSRN 4729284](https://alexandria.unisg.ch/handle/20.500.14171/122125)). It has been independently re-implemented on QuantConnect ([QuantConnect](https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/p1)).

**What this means for the study:** the relative-volume filters (pre-market relative volume ≥ 2, intraday ≥ 1.5) follow this idea. The study differs from that paper in entering on a pullback to VWAP after 10:00, instead of a breakout in the first minutes. This study tests whether a later, calmer entry keeps the effect.

**Caution:** the paper's headline returns come from a backtest by authors who also sell trading education. The study cites the method, not the returns, and does not assume they'll repeat.

## 4. Market-level intraday momentum

For the S&P 500 ETF, the first half-hour return (measured from the prior close) predicts the last half-hour return ([Gao, Han, Li and Zhou, Journal of Financial Economics, 2018](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414)). This is a market-level effect late in the day, not a stock-level pullback effect, so it supports the general idea of intraday continuation but not this study's specific setup.

## 5. Option trading costs

The average quoted bid-ask spread on options of S&P 500 stocks has been measured as high as 17.2% ([cited in a 2022 Cambridge conference paper](https://www.jbs.cam.ac.uk/wp-content/uploads/2022/05/2022-ccaf-conference-paper-bryzgalova-pavlova-sikoskaya.pdf)). Traders who time their executions pay effective spreads of less than 40% of conventional measures ([Muravyev and Pearson, Review of Financial Studies, 2020](https://econpapers.repec.org/RePEc:oup:rfinst:v:33:y:2020:i:11:p:4973-5014.)). A small retail trader sending marketable orders is closer to the non-timing case.

**What this means for the study:** the options overlay buys at the ask and sells at the bid (the full quoted spread), skips contracts with spreads over 10% of the midpoint, and reports skip counts. This is deliberately pessimistic.

## 6. VWAP strategies in general

Most published VWAP strategies are retail scripts without out-of-sample tests. They are not evidence. One larger public test of many VWAP settings on futures found that VWAP signals behaved like mean reversion, not trend continuation ([TradingView write-up](https://www.tradingview.com/chart/ES1!/Nor75pZD-Where-the-Edge-Actually-Lives/)). That's a reason to take the null hypothesis seriously: the pullback to VWAP could just as well mark the start of a fade.

## Summary

The literature supports two parts of the hypothesis (news-driven moves continue, high-volume stocks behave differently) and warns against a third (plain gaps fade). A clean test, with honest results either way, adds something either way.
