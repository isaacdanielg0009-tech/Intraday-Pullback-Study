# Exploratory: do gap stocks fade, and is fading them tradeable?

Run Dec 19, 2026. **Exploratory, not a test.** Design data only: the in-sample proxy months, 2025-01-02 to 2025-06-30 (1,046 candidate stock-days: the top 10 gaps of at least 2% each day, from the ~170-stock local list). Code: [`research/fade_explore.py`](../research/fade_explore.py). Data: [`fade_explore_v1.json`](fade_explore_v1.json).

**Number of looks: 30** (6 entry/exit variants, each overall and split 4 ways by gap direction and gap size). With 30 looks, one or two will look good by chance alone, so nothing here counts as evidence.

## 1. The pattern is real on average

Average move from the 09:30 open, measured *in the gap's direction* (negative = the gap fading):

| Gap | Stocks | 09:35 | 10:00 | 10:30 | 12:00 | 14:00 | Close |
|---|---|---|---|---|---|---|---|
| 2–4% | 544 | −0.17% | −0.15% | 0.00% | 0.00% | −0.12% | −0.16% |
| 4–8% | 368 | +0.01% | −0.12% | +0.01% | −0.10% | −0.24% | −0.43% |
| Over 8% | 134 | −0.35% | −0.81% | −0.70% | −1.03% | −1.10% | −1.09% |
| All | 1,046 | −0.13% | −0.22% | −0.09% | −0.16% | −0.29% | −0.38% |

Gaps fade on average, mostly the big ones, and much of the fade on big gaps happens before 10:00.

## 2. Trading the fade doesn't survive costs

Every fade trade pays the same costs as the main study (5 bps slippage each side, 1 bp borrow on shorts).

| Fade trade (all candidates) | Mean | Median | 95% CI by day | Without best 10 trades |
|---|---|---|---|---|
| Enter 09:35, exit 12:00 | −0.11% | −0.07% | −0.42% to +0.21% | −0.21% |
| Enter 09:35, exit at close | +0.12% | −0.07% | −0.35% to +0.59% | −0.02% |
| Enter 09:35, ±0.5 ATR bracket | −0.08% | −0.16% | −0.41% to +0.25% | −0.15% |
| Enter 10:00, exit 12:00 | −0.16% | −0.16% | −0.37% to +0.04% | −0.23% |
| Enter 10:00, exit at close | +0.07% | −0.13% | −0.31% to +0.44% | −0.06% |
| Enter 10:00, ±0.5 ATR bracket | −0.12% | −0.25% | −0.41% to +0.18% | −0.19% |

- **No variant has a by-day confidence interval above zero.** Several are clearly negative.
- **Every positive average has a negative median** and turns negative or flat without its 10 best trades. That's the same outlier pattern that sank the v1 lead.
- **It depends on the April 2025 tariff selloff and rebound.** Excluding April 2–15, the best variant (09:35 to the close) falls from +0.12% to −0.04%.
- **Month to month it swings wildly** (10:00 to the close): Jan −0.29%, Feb +0.52%, Mar −0.47%, Apr +0.66%, May +0.14%, Jun −0.39%.

## 3. The one subgroup worth writing down

**Buying gap-downs at 10:00 and holding to the close:** 487 trades, mean +0.31%, median +0.07%, +0.06% without its 10 best trades, 95% CI by day −0.35% to +0.94%.

It's the only subgroup whose median and trimmed mean both stay positive. It's also consistent with published research on gap reversals. But it's one of 30 looks, the interval includes zero, and early 2025 had a sharp V-shaped market that flatters any "buy the dip" rule.

## Conclusion

Gaps fade on average, but in this data **fading them is not a tradeable edge after costs.** If gap-down reversal is worth testing, the honest route is to write it down as a new rule version *now*, before looking at any other data, and then test it once on 2023–2024 (untouched), the sealed out-of-sample period, and a forward test.
