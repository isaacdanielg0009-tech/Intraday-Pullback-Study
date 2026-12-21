"""Download and cache Alpaca history for the full backtest, then build backtest "days".

Everything is cached under data/hist/ (gitignored) so a run can be stopped and resumed.
Survivorship: the asset list includes inactive (delisted) symbols as well as active ones.
Known gap: symbols Alpaca never listed, or tickers later reused by another company, can't be
recovered from this source; the report says so.
"""
from __future__ import annotations

import gzip
import json
import bisect
import random
from datetime import date, timedelta
from pathlib import Path

from . import premarket, signals, thesis, universe
from .premarket import ET, bar_time
from .run_thesis import utc

POOL = 20   # random universe stocks per day for the random-entry benchmark


def _rd(p: Path):
    with gzip.open(p, "rt") as fh:
        return json.load(fh)


def _wr(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as fh:
        json.dump(obj, fh)
    tmp.replace(p)


def _ever_passes(rows) -> bool:
    run = 0.0
    for i, r in enumerate(rows):
        run += r[3] * r[4]
        if i >= 20:
            run -= rows[i - 20][3] * rows[i - 20][4]
        if i >= 19 and r[3] >= universe.MIN_PRICE and run / 20 >= universe.MIN_ADV:
            return True
    return False


def _stats(last20, sessions) -> universe.DailyStats:
    """RULES section 1 / 3 inputs from the 20 rows before the day: prior close, 14-day ATR, 20-day ADV."""
    trs = [max(h - l, abs(h - p[3]), abs(l - p[3])) for p, (_, h, l, _, _) in zip(last20[-15:-1], last20[-14:])]
    return universe.DailyStats(last20[-1][3], sum(trs) / len(trs), sum(r[3] * r[4] for r in last20) / 20, sessions)


class History:
    def __init__(self, api, root: Path, start: str, end: str, log=print):
        self.api, self.root, self.start, self.end, self.log = api, root, start, end, log

    # ---- universe inputs -------------------------------------------------
    def assets(self):
        p = self.root / "assets.json.gz"
        if not p.exists():
            a = self.api.assets("active") + self.api.assets("inactive")
            _wr(p, [x for x in a if universe.is_common_stock(x)])
        return _rd(p)

    def daily(self):
        """{sym: [[date, h, l, c, v], ...]} for symbols that ever pass the price and volume floors.
        Fetched 200 symbols at a time and pruned as it goes, to keep memory small."""
        p = self.root / "daily.json.gz"
        if not p.exists():
            syms = sorted({a["symbol"] for a in self.assets()} | {"SPY"})
            first = (date.fromisoformat(self.start) - timedelta(days=150)).isoformat()
            self.log(f"daily bars for {len(syms)} symbols")
            keep = {}
            for i in range(0, len(syms), 200):
                got = self.api.bars(syms[i:i + 200], "1Day", utc(first, 0, 0), utc(self.end, 23, 0))
                for sym, rows in got.items():
                    rows = [[b["t"][:10], b["h"], b["l"], b["c"], b["v"]] for b in sorted(rows, key=lambda b: b["t"])]
                    if sym == "SPY" or _ever_passes(rows):
                        keep[sym] = rows
                self.log(f"  {min(i + 200, len(syms))}/{len(syms)} symbols, {len(keep)} kept")
            _wr(p, keep)
        return _rd(p)


    def index(self, daily, assets):
        """Daily rows per common stock, so each day's universe is a quick lookup."""
        commons = {a["symbol"] for a in assets}
        self._idx = {sym: ([r[0] for r in rows], rows) for sym, rows in daily.items()
                     if sym in commons and len(rows) >= universe.MIN_HISTORY}

    def universe_for(self, day) -> dict:
        out = {}
        for sym, (dates, rows) in self._idx.items():
            k = bisect.bisect_left(dates, day)          # rows strictly before `day`
            if k < universe.MIN_HISTORY:
                continue
            st = _stats(rows[k - 20:k], k)
            if st.prior_close >= universe.MIN_PRICE and st.adv20 >= universe.MIN_ADV:
                out[sym] = st
        return out

    # ---- per-day pieces --------------------------------------------------
    def premarket_dv(self, day, syms):
        """{sym: (gap_basis_close or None, dollar volume)} for 04:00-08:44, cached per day."""
        p = self.root / "pm" / f"{day}.json.gz"
        if not p.exists():
            rows = self.api.bars(syms, "15Min", utc(day, 4, 0), utc(day, 8, 44))   # Alpaca's end is inclusive: stop before the 08:45 bar
            out = {}
            for s, bs in rows.items():
                f = premarket.features(s, bs, 1.0, day, strict=False)
                use = [b for b in bs if premarket.START <= bar_time(b).time() < premarket.CUTOFF]
                out[s] = [use[-1]["c"] if use else None, f.dollar_vol]
            _wr(p, out)
        return _rd(p)

    def minutes(self, sym, days: list[str]) -> dict[str, dict]:
        """Regular-session 1-minute bars per day for one symbol, cached per symbol-day."""
        need = [d for d in days if not (self.root / "min" / sym / f"{d}.json.gz").exists()]
        if need:
            rows = self.api.bars([sym], "1Min", utc(need[0], 9, 30), utc(need[-1], 16, 0)).get(sym, [])
            by = {d: [] for d in need}
            for r in rows:
                t = bar_time(r)
                d, m = t.date().isoformat(), signals.minute_of(t)
                if d in by and 0 <= m < 390:
                    by[d].append([m, r["o"], r["h"], r["l"], r["c"], r["v"], r.get("vw", r["c"])])
            for d, v in by.items():
                _wr(self.root / "min" / sym / f"{d}.json.gz", v)
        return {d: {x[0]: signals.Bar(*x) for x in _rd(self.root / "min" / sym / f"{d}.json.gz")} for d in days}

    def headlines(self, sym, day, prev_day):
        p = self.root / "news" / f"{day}.json"
        cache = json.loads(p.read_text()) if p.exists() else {}
        if sym not in cache:
            try:
                items = self.api.news([sym], utc(prev_day, 16, 0), utc(day, 8, 45))
            except Exception:
                items = None
            cache[sym] = None if items is None else len(items)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(cache))
        return cache[sym]

    # ---- build one backtest day -----------------------------------------
    def pm_step(self, day, pm_hist):
        """Warm-up days: record pre-market dollar volume only."""
        uni = self.universe_for(day)
        pm = self.premarket_dv(day, sorted(uni))
        for s in uni:
            pm_hist[s] = (pm_hist.get(s, []) + [pm.get(s, [None, 0.0])[1]])[-20:]

    def build_day(self, day, all_days, pm_hist):
        uni = self.universe_for(day)
        syms = sorted(uni)
        pm = self.premarket_dv(day, syms)
        feats, rvol = {}, {}
        for s in syms:
            basis, dv = pm.get(s, [None, 0.0])
            gap = (basis / uni[s].prior_close - 1) * 100 if basis else None
            feats[s] = premarket.Premarket(s, gap, dv, 0)
            rvol[s] = premarket.relative(dv, pm_hist.get(s, []))
        for s in syms:
            pm_hist[s] = (pm_hist.get(s, []) + [pm.get(s, [None, 0.0])[1]])[-20:]
        passing = thesis.rules_arm(feats, rvol, top_n=None)
        i = all_days.index(day)
        prev_day = all_days[i - 1] if i else day
        news_fail = 0
        for c in passing:                       # RULES v2 needs news for every passing stock
            c.headlines = self.headlines(c.ticker, day, prev_day)
            if c.headlines is None:
                c.extra["news_ok"] = False
                news_fail += 1
        cands = passing[:thesis.TOP_N] + thesis.news_arm(passing)
        prev20 = all_days[max(0, i - 20):i]
        rng = random.Random(int(day.replace("-", "")))
        pool = rng.sample(syms, min(POOL, len(syms)))
        bars, prof = {}, {}
        for c in cands:
            if c.ticker in bars:
                continue
            got = self.minutes(c.ticker, prev20 + [day])
            bars[c.ticker] = got[day]
            prof[c.ticker] = signals.cum_profile([got[d] for d in prev20 if got[d]])
        for s in pool:
            if s not in bars:
                bars[s] = self.minutes(s, [day])[day]
        pool = [s for s in pool if bars.get(s)]
        return {"day": day, "universe": len(syms), "news_failures": news_fail, "bars": bars, "prof": prof, "pool": pool,
                "atr": {s: uni[s].atr14 for s in bars},
                "cands": [{"ticker": c.ticker, "arm": c.arm, "direction": c.direction, "gap_pct": c.gap_pct,
                           "pm_rvol": c.pm_rvol, "headlines": c.headlines} for c in cands]}
