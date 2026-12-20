"""Historical backtest, RULES.md sections 8-9. Uses the same signal and exit code as the live test.

A "day" is a dict:
    {"day": "YYYY-MM-DD",
     "cands": [{"ticker", "arm", "direction", "gap_pct", "pm_rvol", "headlines"}],   # ranked, max 10 per arm
     "bars": {ticker: {minute: signals.Bar}},     # candidates plus the random pool
     "prof": {ticker: cumulative-volume profile or None},
     "atr": {ticker: float},
     "pool": [tickers in the universe that day with bars, for the random benchmark]}
"""
from __future__ import annotations

import random

from . import signals


def run_day(d: dict) -> list[dict]:
    found = []
    for c in d["cands"]:
        t = c["ticker"]
        if t not in d["bars"]:
            continue
        dirn = 1 if c["direction"] == "long" else -1
        sc = signals.scan(d["bars"][t], dirn, d["atr"][t], d["prof"].get(t), 389)
        if sc.status == "signal":
            found.append((sc.signal_m, -(c.get("pm_rvol") or 0), c, dirn))
    found.sort(key=lambda x: (x[0], x[1]))
    taken, out = {}, []
    for m, _, c, dirn in found:
        if taken.get(c["arm"], 0) >= signals.MAX_PER_ARM:
            continue
        tr = _trade(d["bars"][c["ticker"]], m, dirn, d["atr"][c["ticker"]])
        if tr is None:
            continue
        taken[c["arm"]] = taken.get(c["arm"], 0) + 1
        out.append({"day": d["day"], "ticker": c["ticker"], "arm": c["arm"], "direction": c["direction"],
                    "signal_m": m, "gap_pct": c.get("gap_pct"), "headlines": c.get("headlines"), **tr})
    return out


def _trade(bars, m, dirn, atr):
    nb = signals.next_bar(bars, m, 389)
    if nb is None or nb.m >= signals.TIME_EXIT:
        return None
    t = signals.manage(signals.open_trade(nb, dirn, atr), bars, dirn, 389)
    if t.exit is None:
        return None
    return {"entry_m": t.entry_m, "exit_m": t.exit_m, "reason": t.reason, **signals.result(t, dirn)}


class RandomBenchmark:
    """Streaming random-entry benchmark, so days can be processed one at a time.
    For each strategy trade, one random trade on the same day per run.
    same_candidates=False: random pool stock and random direction (RULES benchmark 2).
    same_candidates=True: the strategy trade's own stock and direction (benchmark 3)."""

    def __init__(self, reps=1000, seed=7, same_candidates=False):
        self.reps, self.same = reps, same_candidates
        self.rng = random.Random(seed)
        self.sums, self.counts = [0.0] * reps, [0] * reps

    def add_day(self, d: dict, trades: list[dict]):
        for tr in trades:
            for r in range(self.reps):
                for _try in range(20):
                    if self.same:
                        sym, dirn = tr["ticker"], (1 if tr["direction"] == "long" else -1)
                    else:
                        sym, dirn = self.rng.choice(d["pool"]), self.rng.choice((1, -1))
                    res = _trade(d["bars"][sym], self.rng.randint(signals.FIRST, signals.LAST), dirn, d["atr"][sym])
                    if res:
                        self.sums[r] += res["net_pct"]
                        self.counts[r] += 1
                        break

    def means(self) -> list[float]:
        return [s / c for s, c in zip(self.sums, self.counts) if c]
