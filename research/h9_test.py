"""Idea H9 (turn of the month), exactly as pre-registered in ideas/H9_turn_of_month.md.

    PYTHONPATH=src python3 research/h9_test.py
Uses dividend-adjusted SPY from data/v3/daily.json.gz. Writes results/h9_turn_of_month.json.
"""
from __future__ import annotations

import gzip
import json
import random
import sys
from pathlib import Path
from statistics import mean

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from ips import metrics  # noqa: E402

START, END, SLIP = "2016-01-04", "2025-06-30", 0.0001


def run(spy_rows):
    rows = [r for r in spy_rows if r[0] <= END]
    d = [r[0] for r in rows]
    c = [r[4] for r in rows]
    idx = [i for i in range(1, len(d)) if d[i] >= START]
    ret = {i: c[i] / c[i - 1] - 1 for i in idx}
    # window days: last trading day of a month + first three of the next; label each window by its month-end
    in_win, month_of = set(), {}
    for i in range(1, len(d)):
        if i + 1 < len(d) and d[i][:7] != d[i + 1][:7]:          # d[i] = last trading day of its month
            for k in (i, i + 1, i + 2, i + 3):
                if k < len(d):
                    in_win.add(k)
                    month_of[k] = d[i][:7]
    strat = []
    for i in idx:
        r = ret[i] if i in in_win else 0.0
        if i in in_win and (i - 1) not in in_win:
            r = c[i] / (c[i - 1] * (1 + SLIP)) - 1                   # bought at the prior close
        if i in in_win and (i + 1) not in in_win:
            r = (c[i] * (1 - SLIP)) / (c[i - 1] if (i - 1) in in_win else c[i - 1] * (1 + SLIP)) - 1
        strat.append(r * 100)
    win = [ret[i] * 100 for i in idx if i in in_win]
    other = [ret[i] * 100 for i in idx if i not in in_win]
    by = {}
    for i in idx:
        m = month_of.get(i, d[i][:7])
        by.setdefault(m, {"w": [], "o": []})["w" if i in in_win else "o"].append(ret[i] * 100)
    months = [m for m, v in by.items() if v["w"] and v["o"]]
    rng = random.Random(9)
    diffs = []
    for _ in range(10_000):
        s = [rng.choice(months) for _ in months]
        w = [x for m in s for x in by[m]["w"]]
        o = [x for m in s for x in by[m]["o"]]
        diffs.append(mean(w) - mean(o))
    diffs.sort()
    spy = [ret[i] * 100 for i in idx]
    return {"dates": [d[idx[0]], d[idx[-1]]], "months": len(months), "window_days": len(win), "other_days": len(other),
            "window_avg_daily_pct": round(mean(win), 4), "other_avg_daily_pct": round(mean(other), 4),
            "difference_pct": round(mean(win) - mean(other), 4),
            "difference_ci95_by_month": [round(diffs[250], 4), round(diffs[9749], 4)],
            "strategy": metrics.risk_adjusted(strat), "spy_buy_hold": metrics.risk_adjusted(spy)}


def main():
    with gzip.open(REPO / "data" / "v3" / "daily.json.gz", "rt") as fh:
        spy = json.load(fh)["SPY"]
    res = run(spy)
    (REPO / "results" / "h9_turn_of_month.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
