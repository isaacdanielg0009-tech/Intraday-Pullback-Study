"""Idea H3b, exactly as pre-registered in ideas/H3b_ride_green_days_volatile.md.

usage: python3 h3b_test.py DAILY_JSON_GZ OUT.json
Event dates: FOMC decisions (federalreserve.gov calendars), CPI and Employment Situation
releases (bls.gov release schedules), 2023-01 to 2025-06.
"""
import gzip, json, random, sys
from collections import defaultdict
from statistics import mean, median

FOMC = "2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 " \
       "2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 " \
       "2025-01-29 2025-03-19 2025-05-07 2025-06-18"
CPI = "2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13 2023-07-12 2023-08-10 2023-09-13 " \
      "2023-10-12 2023-11-14 2023-12-12 2024-01-11 2024-02-13 2024-03-12 2024-04-10 2024-05-15 2024-06-12 " \
      "2024-07-11 2024-08-14 2024-09-11 2024-10-10 2024-11-13 2024-12-11 2025-01-15 2025-02-12 2025-03-12 " \
      "2025-04-10 2025-05-13 2025-06-11"
JOBS = "2023-01-06 2023-02-03 2023-03-10 2023-04-07 2023-05-05 2023-06-02 2023-07-07 2023-08-04 2023-09-01 " \
       "2023-10-06 2023-11-03 2023-12-08 2024-01-05 2024-02-02 2024-03-08 2024-04-05 2024-05-03 2024-06-07 " \
       "2024-07-05 2024-08-02 2024-09-06 2024-10-04 2024-11-01 2024-12-06 2025-01-10 2025-02-07 2025-03-07 " \
       "2025-04-04 2025-05-02 2025-06-06"
EV = set((FOMC + " " + CPI + " " + JOBS).split())
START, END, TOP, SLIP = "2023-01-03", "2025-06-30", 20, 0.0005

with gzip.open(sys.argv[1], "rt") as fh:
    daily = json.load(fh)
days = sorted(r[0] for r in daily["SPY"] if r[0] <= END)
nxt = {d: days[i + 1] for i, d in enumerate(days[:-1])}
C = {s: {r[0]: r[3] for r in rows} for s, rows in daily.items() if s != "SPY"}
IDX = {s: [r[0] for r in rows] for s, rows in daily.items() if s != "SPY"}
ROWS = {s: rows for s, rows in daily.items() if s != "SPY"}


def top20(d):
    """Universe and ATR% as of the close of d (rows through d)."""
    import bisect
    out = []
    for s, ds in IDX.items():
        k = bisect.bisect_right(ds, d)
        if k < 60 or ds[k - 1] != d:
            continue
        rows = ROWS[s][k - 20:k]
        adv = sum(r[3] * r[4] for r in rows) / 20
        px = rows[-1][3]
        if px < 10 or adv < 50e6:
            continue
        tr = [max(b[1] - b[2], abs(b[1] - a[3]), abs(b[2] - a[3])) for a, b in zip(rows[-15:-1], rows[-14:])]
        out.append((sum(tr) / len(tr) / px, s))
    out.sort(reverse=True)
    return [s for _, s in out[:TOP]]


trades, holding, basket_prev, bench_daily, strat_daily = [], {}, [], {}, defaultdict(list)
test = [d for d in days if START <= d]
for d in test:
    tops = top20(d)
    # benchmark 1: hold today's top 20 until tomorrow's close, equal weight, costs on changes
    if d in nxt:
        e = nxt[d]
        rets = [C[s][e] / C[s][d] - 1 for s in tops if e in C[s] and d in C[s]]
        changed = len(set(tops) - set(basket_prev)) / TOP if basket_prev else 1.0
        if rets:
            bench_daily[e] = mean(rets) - 2 * SLIP * changed
        basket_prev = tops
    # signals: green day among today's top 20 -> buy at the next session's close
    for s in tops:
        ds = IDX[s]
        prev_ok = d in C[s]
        i = ds.index(d)
        if i == 0 or not prev_ok or C[s][d] <= C[s][ds[i - 1]] or holding.get(s, "") >= d:
            continue
        e = nxt.get(d)
        if e is None or e in EV or nxt.get(e) in EV or e not in C[s]:
            continue
        # walk forward on the stock's own sessions
        j = ds.index(e)
        x = j + 1
        while x < len(ds):
            if nxt.get(ds[x]) in EV:            # sell at the close before an event day
                break
            if C[s][ds[x]] < C[s][ds[x - 1]]:   # first red day
                break
            x += 1
        x = min(x, len(ds) - 1)                 # stopped trading / data end: last close
        exit_d = ds[x]
        if exit_d <= e:
            continue
        holding[s] = exit_d
        ent, ex = C[s][e] * (1 + SLIP), C[s][exit_d] * (1 - SLIP)
        trades.append({"sym": s, "signal": d, "entry": e, "exit": exit_d, "ret_pct": (ex / ent - 1) * 100})
        for k in range(j + 1, x + 1):            # daily returns while held, costs on entry and exit
            base = ent if k == j + 1 else C[s][ds[k - 1]]
            end = ex if k == x else C[s][ds[k]]
            strat_daily[ds[k]].append(end / base - 1)

r = [t["ret_pct"] for t in trades]
by = defaultdict(list)
for t in trades:
    by[t["entry"]].append(t["ret_pct"])
rng = random.Random(3)
keys = list(by)
ms = sorted(mean([x for k in (rng.choice(keys) for _ in keys) for x in by[k]]) for _ in range(10_000))


def acct(series_days, fn):
    eq, peak, dd, xs = 1.0, 1.0, 0.0, []
    for d in series_days:
        x = fn(d)
        xs.append(x)
        eq *= 1 + x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    m = mean(xs)
    sd = (sum((v - m) ** 2 for v in xs) / (len(xs) - 1)) ** 0.5
    return {"total_pct": round((eq - 1) * 100, 1), "max_dd_pct": round(dd * 100, 1),
            "sharpe": round(m / sd * 252 ** 0.5, 2) if sd else None}


tdays = [d for d in test if d != test[0]]
inv = [d for d in tdays if strat_daily.get(d)]
strat = acct(tdays, lambda d: mean(strat_daily[d]) if strat_daily.get(d) else 0.0)
bench = acct(tdays, lambda d: bench_daily.get(d, 0.0))
spy = {r_[0]: r_[3] for r_ in daily["SPY"]}
spyacct = acct(tdays, lambda d: spy[d] / spy[days[days.index(d) - 1]] - 1)
per_inv_strat = mean(mean(strat_daily[d]) for d in inv) * 100
per_day_bench = mean(bench_daily.get(d, 0.0) for d in tdays) * 100
res = {"dates": [START, END], "event_days": len(EV), "trades": len(r), "mean_pct": round(mean(r), 3),
       "median_pct": round(median(r), 3), "win_rate_pct": round(100 * sum(x > 0 for x in r) / len(r), 1),
       "ci95_by_entry_day": [round(ms[250], 3), round(ms[9749], 3)],
       "mean_without_best_10_pct": round(mean(sorted(r)[:-10]), 3),
       "avg_hold_sessions": round(mean(IDX[t["sym"]].index(t["exit"]) - IDX[t["sym"]].index(t["entry"]) for t in trades), 2),
       "days_invested": len(inv), "share_days_invested_pct": round(100 * len(inv) / len(tdays), 1),
       "account_strategy": strat, "account_benchmark_top20_hold": bench, "account_spy": spyacct,
       "per_invested_day_strategy_pct": round(per_inv_strat, 4), "per_day_benchmark_pct": round(per_day_bench, 4),
       "delisted_exits": sum(1 for t in trades if t["exit"] < END and t["exit"] == IDX[t["sym"]][-1])}
json.dump({**res, "trades_list": trades}, open(sys.argv[2], "w"))
print(json.dumps(res, indent=1))
