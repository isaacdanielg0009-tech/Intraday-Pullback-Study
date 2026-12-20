# Idea H5: after a big SPY day, does after-hours drift the other way?

Written and committed **before** any test, on 2026-12-19. Side idea; one test, run once; reported whatever it shows.

## Question

Does the size and direction of SPY's regular-session day predict what SPY does after hours?

- **Day move (x):** SPY's close-to-close return (prior 16:00 close to today's 16:00 close).
- **After-hours drift (y):** from the open of the 16:00 extended-hours bar to the close of the last bar at or before 19:59 ET.
- **Overnight (y2, secondary):** today's close to the next 09:30 open.

## Tests

1. Correlation and regression slope of y on x, all days. The idea predicts a **negative** slope.
2. **Trade:** when |x| ≥ 1.0%, fade it after hours: short at 16:00 after an up day, buy after a down day, exit by 19:59. Costs 2 bp each side (after-hours spreads are wider).
3. Benchmark: the same after-hours trade in the same direction as the fade, on all days with |x| < 1%, to see whether big days are special.

Also, descriptively: Micron's overnight vs. intraday returns over the same local data, to check the claim that its gains come overnight.

## Data

SPY 1-minute extended-hours bars from the local pre-market files and daily closes, 2024-12-02 to 2026-05-29 (development copy only; no validation or sealed data).

## What would count

A negative slope whose 95% bootstrap interval excludes zero, **and** the fade trade's mean after costs above zero with an interval above zero.

## Result (run once, 2026-12-19, after the commit above)

371 days with after-hours data.

| | Value |
|---|---|
| Correlation, day move vs. after-hours drift | +0.06 |
| Slope (after-hours % per 1% day move) | +0.019, 95% CI −0.019 to +0.050 |
| After-hours drift after +1% days | +0.10% (kept going up) |
| After-hours drift after −1% days | +0.01% |
| Overnight (close to next open) correlation | −0.01 |
| **Fade trade on big days** (82) | **−0.08% mean, 33% wins, 95% CI −0.16% to −0.01%** |
| Same fade on smaller days (289) | −0.02% mean, CI −0.06% to +0.02% |

**H5 fails, in the opposite direction.** After big days, SPY's after-hours drift went slightly *with* the day, not against it, and fading big days lost money with an interval entirely below zero. The continuation side isn't an edge either: the drift is about the size of the after-hours trading costs. Idea closed.

Micron, same local dates (2024-12-02 to 2026-05-29): close-to-open compounded +271.9%, open-to-close +164.9%. Both positive in this window.
