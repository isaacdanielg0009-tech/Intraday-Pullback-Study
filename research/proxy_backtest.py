"""In-sample PROXY backtest of RULES v1 on a local data copy (not the full rules universe).

Differences from the full backtest (all stated in the report):
  - universe: a fixed list of ~170 liquid stocks chosen in 2026 (survivorship bias: it favors
    stocks that did well), instead of the daily filter with delisted names
  - gap: the 09:30 open vs the prior close, instead of the 08:30-08:44 pre-market bar
  - pre-market dollar volume and relative volume tests: skipped (no per-stock pre-market data)
  - news: not available for this period, so the news breakdown is empty
  - in-sample dates only (<= 2025-06-30); nothing after that is read

usage:
  python3 -I proxy_backtest.py run DATA_DIR SRC_DIR PART.json START END [REPS]
  python3 -I proxy_backtest.py merge SRC_DIR OUT.json PART1.json PART2.json ...
"""
import csv, gzip, json, sys
from collections import defaultdict
from pathlib import Path

IN_SAMPLE_END = "2025-06-30"
ETFS = {"BNO", "IEO", "IWM", "OIH", "QQQ", "SMH", "SPY", "TLT", "UNG", "USO", "XES", "XLE", "XLF", "XLK", "XOP", "BRK-B"}


def load_daily(data):
    daily = defaultdict(list)
    with gzip.open(data / "dev/daily_bars.csv.gz", "rt") as fh:
        for r in csv.DictReader(fh):
            if r["date"] <= IN_SAMPLE_END:
                daily[r["symbol"]].append((r["date"], float(r["High"]), float(r["Low"]), float(r["Close"]), float(r["Volume"])))
    for s in daily:
        daily[s].sort()
    return daily


def prior(daily, sym, day):
    rows = [x for x in daily.get(sym, []) if x[0] < day]
    if len(rows) < 60:
        return None
    trs = [max(h - l, abs(h - rows[i - 1][3]), abs(l - rows[i - 1][3])) for i, (_, h, l, _, _) in enumerate(rows) if i > 0][-14:]
    return rows[-1][3], sum(trs) / len(trs), sum(c * v for _, _, _, c, v in rows[-20:]) / 20


def iter_days(data, start, end):
    """Yields backtest day dicts (see ips.backtest) for in-sample dates start..end."""
    from ips import signals
    assert end <= IN_SAMPLE_END, "out-of-sample dates are sealed"
    daily = load_daily(data)
    all_days = sorted(p.name[:10] for p in (data / "dev/days").glob("*.csv.gz") if p.name[:10] <= end)
    warm = [d for d in all_days if d < start][-20:]
    test = [d for d in all_days if d >= start]
    hist = defaultdict(list)
    for day in warm + test:
        bars = defaultdict(dict)
        with gzip.open(data / f"dev/days/{day}.csv.gz", "rt") as fh:
            for r in csv.DictReader(fh):
                if r["symbol"] in ETFS:
                    continue
                m = int(r["minute"])
                o, h, l, c, v = (float(r[k]) for k in ("open", "high", "low", "close", "volume"))
                bars[r["symbol"]][m] = signals.Bar(m, o, h, l, c, v, (h + l + c) / 3)
        prof = {s: signals.cum_profile(hist[s]) for s in bars}
        for s, b in bars.items():
            hist[s] = (hist[s] + [b])[-20:]
        if day in warm:
            continue
        atr, pool, cands = {}, [], []
        for s, b in bars.items():
            ps = prior(daily, s, day)
            if not ps or 0 not in b or prof[s] is None:
                continue
            pc, a, adv = ps
            if pc < 10 or adv < 50e6:
                continue
            atr[s] = a
            pool.append(s)
            gap = (b[0].o / pc - 1) * 100
            if abs(gap) >= 2:
                cands.append({"ticker": s, "arm": "rules", "direction": "long" if gap > 0 else "short",
                              "gap_pct": round(gap, 2), "pm_rvol": abs(gap), "headlines": None})
        cands.sort(key=lambda c: -c["pm_rvol"])   # proxy ranking: largest gap first (no pre-market volume)
        yield {"day": day, "cands": cands[:10], "bars": bars, "prof": prof, "atr": atr, "pool": sorted(pool)}, daily


def run(data, start, end, reps, part):
    from ips import backtest
    seed = int(start.replace('-', '')) % 10_000
    rb, same = backtest.RandomBenchmark(reps, seed=seed), backtest.RandomBenchmark(reps, seed=seed + 1, same_candidates=True)
    trades, counted, daily = [], [], None
    for d, daily in iter_days(data, start, end):
        t = backtest.run_day(d)
        trades += t
        rb.add_day(d, t)
        same.add_day(d, t)
        counted.append(d["day"])
    spy = [x for x in daily["SPY"] if x[0] <= counted[-1]]
    spy_prev = [x for x in spy if x[0] < counted[0]][-1][3]
    part.write_text(json.dumps({"spy": [counted[0], spy_prev, counted[-1], spy[-1][3]], "days": counted, "trades": trades, "rb": [rb.sums, rb.counts],
                                "same": [same.sums, same.counts]}))
    print(part.name, len(counted), "days", len(trades), "trades")


def merge(out, parts):
    from ips import metrics
    P = [json.loads(Path(p).read_text()) for p in parts]
    days = sorted(d for p in P for d in p["days"])
    trades = sorted((t for p in P for t in p["trades"]), key=lambda t: (t["day"], t["entry_m"]))
    reps = len(P[0]["rb"][0])

    def means(k):
        s = [sum(p[k][0][r] for p in P) for r in range(reps)]
        c = [sum(p[k][1][r] for p in P) for r in range(reps)]
        return [a / b for a, b in zip(s, c) if b]

    summ = metrics.summary(trades)
    first = min(P, key=lambda p: p["spy"][0])["spy"][1]
    last = max(P, key=lambda p: p["spy"][2])["spy"][3]
    summ["strategy_return_on_10k_pct"] = round(summ.get("total_net_usd", 0) / 10_000 * 100, 2)
    summ["spy_buy_hold_pct"] = round((last / first - 1) * 100, 2)
    rb, same = means("rb"), means("same")
    res = {"kind": "in-sample PROXY backtest, RULES v1", "first_day": days[0], "last_day": days[-1], "days": len(days),
           "summary": summ,
           "random_entry": {"mean_of_runs_pct": round(sum(rb) / len(rb), 4), "p_value": metrics.p_value(summ.get("expectancy_pct", 0), rb), "runs": len(rb)},
           "random_time_same_candidates": {"mean_of_runs_pct": round(sum(same) / len(same), 4), "p_value": metrics.p_value(summ.get("expectancy_pct", 0), same), "runs": len(same)},
           "breakdowns": metrics.standard_breakdowns(trades), "trades": trades}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("trades",)}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        sys.path.insert(0, sys.argv[3])
        run(Path(sys.argv[2]), sys.argv[5], sys.argv[6], int(sys.argv[7]) if len(sys.argv) > 7 else 1000, Path(sys.argv[4]))
    else:
        sys.path.insert(0, sys.argv[2])
        merge(sys.argv[3], sys.argv[4:])
