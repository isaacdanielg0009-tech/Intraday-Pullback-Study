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
