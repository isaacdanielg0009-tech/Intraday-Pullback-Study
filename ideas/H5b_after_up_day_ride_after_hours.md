# Idea H5b: after a +1% SPY day, buy at 16:00 and sell by 19:59

Written on 2026-12-19. **This pattern came from the H5 data** (after +1% days, after-hours drift averaged +0.10%), so it can't be tested on those dates. It is tested **forward only**, on days after 2026-12-28.

- **Signal:** SPY's close-to-close return is +1.0% or more.
- **Trade:** buy at the open of the 16:00 extended-hours bar, sell at the close of the last bar at or before 19:59. Shares only, since options don't trade after hours.
- **Costs:** 2 bp each side.
- **Report:** after at least 30 signal days (about 9 months). Mean after costs with a bootstrap interval above zero to count.
