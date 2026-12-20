"""Blind feasibility check for RULES v1 (Intraday Pullback Study).

Counts how often the rules would produce candidates and signals. It computes NO trade outcomes:
no exits, no returns, no win rates. That keeps the check from influencing the rules.

Data limits (local copy only): ~183 liquid symbols, regular-session minutes, no per-stock
pre-market. The pre-market gap is approximated by the 09:30 open vs the prior close, and the
pre-market volume tests are skipped. In-sample dates only (<= 2025-06-30).

usage: python3 penn_feasibility.py DATA_DIR OUT_JSON [END_DATE]
"""
import csv, gzip, json, sys, statistics as st
from collections import defaultdict, deque, Counter
from pathlib import Path

DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2])
END = sys.argv[3] if len(sys.argv) > 3 else "2025-06-30"
GAP, MIN_PX, MIN_ADV, MIN_HIST = 0.02, 10.0, 50e6, 60
TOUCH, BROKEN, RVOL = 0.10, 0.50, 1.5
FIRST, LAST = 30, 74            # 10:00 bar .. 10:44 bar (minute 0 = 09:30)
TOP_N, MAX_DAY = 10, 5
EXTEND = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0   # leg away from VWAP required before the touch (x ATR)

daily = defaultdict(list)
with gzip.open(DATA / "dev/daily_bars.csv.gz", "rt") as fh:
    for r in csv.DictReader(fh):
        daily[r["symbol"]].append((r["date"], float(r["High"]), float(r["Low"]), float(r["Close"]), float(r["Volume"])))
for s in daily:
    daily[s].sort()


def prior_stats(sym, day):
    rows = [x for x in daily.get(sym, []) if x[0] < day]
    if len(rows) < MIN_HIST:
        return None
    pc = rows[-1][3]
    trs = [max(h - l, abs(h - rows[i - 1][3]), abs(l - rows[i - 1][3])) for i, (_, h, l, _, _) in enumerate(rows) if i > 0][-14:]
    adv = st.mean(c * v for _, _, _, c, v in rows[-20:])
    return pc, st.mean(trs), adv


days = sorted(p.name[:10] for p in (DATA / "dev/days").glob("*.csv.gz") if p.name[:10] <= END)
cumhist = defaultdict(lambda: deque(maxlen=20))
sums = defaultdict(lambda: [0.0] * 390)
per_day, sig_minutes, veto = [], Counter(), Counter()

for day in days:
    bars = defaultdict(dict)
    with gzip.open(DATA / f"dev/days/{day}.csv.gz", "rt") as fh:
        for r in csv.DictReader(fh):
            bars[r["symbol"]][int(r["minute"])] = tuple(float(r[k]) for k in ("open", "high", "low", "close", "volume"))
    universe, cands = [], []
    for sym, b in bars.items():
        cum, c = [0.0] * 390, 0.0
        for m in range(390):
            c += b[m][4] if m in b else 0.0
            cum[m] = c
        ps = prior_stats(sym, day)
        warm = len(cumhist[sym]) == 20
        sm = sums[sym]
        prof = [x / 20 for x in sm] if warm else None
        if warm:
            old = cumhist[sym][0]
            for m in range(390):
                sm[m] -= old[m]
        for m in range(390):
            sm[m] += cum[m]
        cumhist[sym].append(cum)
        if not ps or 0 not in b:
            continue
        pc, atr, adv = ps
        if pc < MIN_PX or adv < MIN_ADV:
            continue
        universe.append(sym)
        gap = b[0][0] / pc - 1
        if abs(gap) >= GAP and warm:
            cands.append((abs(gap), sym, 1 if gap > 0 else -1, atr, prof, cum))
    cands.sort(reverse=True)
    cands = cands[:TOP_N]
    sigs = []
    for _, sym, d, atr, prof, cum in cands:
        b = bars[sym]
        pv = vv = 0.0
        broken = False
        extended = EXTEND == 0
        for m in range(LAST + 1):
            if m not in b:
                continue
            o, h, l, c, v = b[m]
            pv += (h + l + c) / 3 * v
            vv += v
            vwap = pv / vv if vv else c
            if (vwap - c) * d > BROKEN * atr:
                broken = True
            if m < FIRST:
                if (c - vwap) * d >= EXTEND * atr:
                    extended = True
                continue
            if not extended:
                if (c - vwap) * d >= EXTEND * atr:
                    extended = True
                continue
            touch = (l <= vwap + TOUCH * atr) if d > 0 else (h >= vwap - TOUCH * atr)
            side = (c > vwap) if d > 0 else (c < vwap)
            active = prof[m] > 0 and cum[m] / prof[m] >= RVOL
            if touch and side:
                if broken:
                    veto["broken"] += 1; break
                if not active:
                    veto["low_rvol"] += 1; continue
                sigs.append((m, sym)); break
    sigs.sort()
    for m, _ in sigs[:MAX_DAY]:
        sig_minutes[m] += 1
    per_day.append({"day": day, "universe": len(universe), "candidates": len(cands),
                    "signals": len(sigs), "taken": min(len(sigs), MAX_DAY)})

counted = per_day[20:]   # skip warm-up days
tk = [x["taken"] for x in counted]
res = {
    "note": "Counts only. No outcomes computed. Gap proxied by 09:30 open; pre-market volume tests skipped.",
    "days": len(counted), "first": counted[0]["day"], "last": counted[-1]["day"],
    "universe_median": st.median(x["universe"] for x in counted),
    "candidates_per_day_mean": round(st.mean(x["candidates"] for x in counted), 2),
    "days_with_candidates": sum(1 for x in counted if x["candidates"]),
    "trades_per_day_mean": round(st.mean(tk), 2),
    "days_with_trade": sum(1 for t in tk if t),
    "total_trades": sum(tk),
    "trades_per_day_hist": dict(sorted(Counter(tk).items())),
    "signal_time_buckets": {f"10:{a:02d}-10:{a+14:02d}": sum(n for m, n in sig_minutes.items() if a <= m - 30 < a + 15) for a in (0, 15, 30)},
    "vetoes": dict(veto), "extend_atr": EXTEND,
    "per_day": counted,
}
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "per_day"}, indent=1))
