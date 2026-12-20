"""Idea H6 (golden cross), exactly as pre-registered in ideas/H6_golden_cross.md.

    PYTHONPATH=src python3 research/h6_golden_cross.py

Needs opening prices, which the main backtest's daily cache doesn't keep, so it downloads daily bars
(with opens, split-adjusted) for every symbol in that cache, from late 2021 so the 200-day average
exists by January 2023. Cached in data/h6/. Signals whose 20-session hold would run past 2025-06-30
are dropped, so no sealed out-of-sample data is used.
"""
from __future__ import annotations

import gzip
import json
import random
import sys
from pathlib import Path
from statistics import mean, median

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

START, END, SLIP = "2023-01-03", "2025-06-30", 0.0005
HOLDS = {"a_open_to_close": 0, "b_5_sessions": 4, "c_20_sessions": 19}   # sessions after entry day


def load_or_fetch():
    f = REPO / "data" / "h6" / "daily_open.json.gz"
    if f.exists():
        with gzip.open(f, "rt") as fh:
            return json.load(fh)
    from ips.alpaca_data import Client
    from ips.run_thesis import utc
    with gzip.open(REPO / "data" / "hist" / "daily.json.gz", "rt") as fh:
        syms = sorted(s for s in json.load(fh) if s != "SPY")
    api = Client()
    out = {}
    for i in range(0, len(syms), 200):
        got = api.bars(syms[i:i + 200], "1Day", utc("2021-11-01", 0, 0), utc(END, 23, 0))
        for s, rows in got.items():
            out[s] = [[b["t"][:10], b["o"], b["h"], b["l"], b["c"], b["v"]] for b in sorted(rows, key=lambda b: b["t"])]
        print(f"  {min(i + 200, len(syms))}/{len(syms)} symbols")
    f.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(f, "wt") as fh:
        json.dump(out, fh)
    return out


def sma(c, i, n):
    return sum(c[i - n + 1:i + 1]) / n


def eligible(rows, i):
    """Universe on day i, using data through day i: close ≥ $10, 20-day ADV ≥ $50M, ≥ 200 sessions."""
    if i < 219:
        return False
    adv = sum(r[4] * r[5] for r in rows[i - 19:i + 1]) / 20
    return rows[i][4] >= 10 and adv >= 50e6


def trade(rows, i, h):
    e = rows[i + 1][1] * (1 + SLIP)
    x = rows[i + 1 + h][4] * (1 - SLIP)
    return (x / e - 1) * 100


def main():
    data = load_or_fetch()
    sig, pools = [], {}
    for s, rows in data.items():
        c = [r[4] for r in rows]
        dates = [r[0] for r in rows]
        last_ok = max((k for k in range(len(rows)) if dates[k] <= END), default=-1)
        ok = [i for i in range(len(rows)) if START <= dates[i] and i + 20 <= last_ok and eligible(rows, i)]
        pools[s] = ok
        for i in ok:
            a, b = sma(c, i, 50), sma(c, i, 200)
            pa, pb = sma(c, i - 1, 50), sma(c, i - 1, 200)
            if a > b and pa <= pb and all(sma(c, k, 50) < sma(c, k, 200) for k in range(i - 20, i)):
                sig.append((s, i))
    res = {"dates": [START, END], "signals": len(sig), "symbols_scanned": len(data)}
    rng = random.Random(6)
    for name, h in HOLDS.items():
        r = [trade(data[s], i, h) for s, i in sig]
        by = {}
        for (s, i), v in zip(sig, r):
            by.setdefault(data[s][i][0], []).append(v)
        keys = list(by)
        ms = sorted(mean([x for k in (rng.choice(keys) for _ in keys) for x in by[k]]) for _ in range(10_000))
        rand = []
        for _ in range(1000):
            rand.append(mean(trade(data[s], rng.choice(pools[s]), h) for s, _ in sig))
        res[name] = {"trades": len(r), "mean_pct": round(mean(r), 3), "median_pct": round(median(r), 3),
                     "win_rate_pct": round(100 * sum(v > 0 for v in r) / len(r), 1),
                     "ci95_by_signal_day": [round(ms[250], 3), round(ms[9749], 3)],
                     "random_days_mean_pct": round(mean(rand), 3),
                     "beat_random_share_of_runs": round(sum(m < mean(r) for m in rand) / 1000, 3)}
    out = REPO / "results" / "h6_golden_cross.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
