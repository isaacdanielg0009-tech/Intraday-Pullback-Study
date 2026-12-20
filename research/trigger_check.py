"""Validation checks for the in-sample proxy lead: "the pullback trigger beats random timing on the
same stocks". In-sample dates only. These are diagnostics on one lead; they do not change RULES v1.

Checks
  1. Look-ahead audit: every signal is recomputed with all later bars removed, then with later
     bars scrambled. The signal minute must not change.
  2. Exhaustive same-stock timing: for each trade, the strategy result minus the average of
     entering the same stock, same direction, at EVERY other minute 10:00-10:44 (no sampling noise).
  3. Time-matched: the same, but only entries within 5 minutes of the signal. If the advantage is
     only a time-of-day effect, it should vanish here.
  4. Cluster bootstrap by day (trades on the same day share market moves), 10,000 resamples.
  5. Stability: first half vs second half of the period, long vs short.
  6. Placebo triggers on all candidates: enter at 10:00; first VWAP touch without the close/volume
     conditions; first close on the WRONG side of VWAP. The real rule should beat these.

usage: python3 -I trigger_check.py DATA_DIR SRC_DIR OUT.json START END
"""
import json, random, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proxy_backtest import iter_days  # noqa: E402


def placebo_minute(bars, d, atr, kind):
    from ips import signals as S
    pv = vv = 0.0
    leg = False
    for m in range(S.LAST + 1):
        b = bars.get(m)
        if b is None:
            continue
        pv += b.vw * b.v
        vv += b.v
        vwap = pv / vv
        if m >= S.FIRST:
            if kind == "at_10":
                return m
            if leg and kind == "touch_only" and (b.l <= vwap + S.TOUCH * atr if d > 0 else b.h >= vwap - S.TOUCH * atr):
                return m
            if leg and kind == "wrong_side" and ((b.c < vwap) if d > 0 else (b.c > vwap)):
                return m
        if (b.c - vwap) * d >= S.LEG * atr:
            leg = True
    return None


def cluster_ci(rows, key, reps=10_000, seed=3):
    by = defaultdict(list)
    for r in rows:
        by[r["day"]].append(r[key])
    days = list(by)
    rng = random.Random(seed)
    ms = []
    for _ in range(reps):
        xs = [x for d in (rng.choice(days) for _ in days) for x in by[d]]
        ms.append(sum(xs) / len(xs))
    ms.sort()
    return round(ms[int(0.025 * reps)], 4), round(ms[int(0.975 * reps) - 1], 4)


def main(data, src, out, start, end):
    sys.path.insert(0, src)
    from ips import backtest, signals as S
    rows, placebo, audit_fail = [], defaultdict(list), 0
    minute_curve = defaultdict(list)
    for d, _ in iter_days(Path(data), start, end):
        trades = backtest.run_day(d)
        for t in trades:
            bars, dirn, atr, m0 = d["bars"][t["ticker"]], (1 if t["direction"] == "long" else -1), d["atr"][t["ticker"]], t["signal_m"]
            prof = d["prof"][t["ticker"]]
            # 1. look-ahead audit
            trunc = {m: b for m, b in bars.items() if m <= m0}
            scr = dict(trunc)
            for m, b in bars.items():
                if m > m0:
                    scr[m] = S.Bar(m, b.o * 1.5, b.h * 1.5, b.l * 0.5, b.c * 0.7, b.v * 9, b.vw * 0.6)
            if S.scan(trunc, dirn, atr, prof, m0).signal_m != m0 or S.scan(scr, dirn, atr, prof, 389).signal_m != m0:
                audit_fail += 1
            # 2-3. every other entry minute in the window, same stock and direction
            alt = {}
            for m in range(S.FIRST, S.LAST + 1):
                r = backtest._trade(bars, m, dirn, atr)
                if r:
                    alt[m] = r["net_pct"]
                    minute_curve[(m - S.FIRST) // 5].append(r["net_pct"])
            others = [v for m, v in alt.items() if m != m0]
            near = [v for m, v in alt.items() if m != m0 and abs(m - m0) <= 5]
            if not others:
                continue
            rows.append({"day": t["day"], "ticker": t["ticker"], "direction": t["direction"], "signal_m": m0,
                         "net": t["net_pct"], "all_mean": mean(others), "near_mean": mean(near) if near else None,
                         "diff_all": t["net_pct"] - mean(others),
                         "diff_near": (t["net_pct"] - mean(near)) if near else None})
        # 6. placebos on every candidate (not only traded ones)
        for c in d["cands"]:
            bars = d["bars"].get(c["ticker"])
            if not bars or d["prof"].get(c["ticker"]) is None:
                continue
            dirn, atr = (1 if c["direction"] == "long" else -1), d["atr"][c["ticker"]]
            for kind in ("at_10", "touch_only", "wrong_side"):
                m = placebo_minute(bars, dirn, atr, kind)
                r = backtest._trade(bars, m, dirn, atr) if m is not None else None
                if r:
                    placebo[kind].append({"day": d["day"], "net": r["net_pct"]})

    half = sorted({r["day"] for r in rows})[len({r["day"] for r in rows}) // 2]
    near_rows = [r for r in rows if r["diff_near"] is not None]

    def block(rs, label):
        if not rs:
            return {"label": label, "trades": 0}
        return {"label": label, "trades": len(rs), "strategy_mean": round(mean(r["net"] for r in rs), 4),
                "other_minutes_mean": round(mean(r["all_mean"] for r in rs), 4),
                "advantage_mean": round(mean(r["diff_all"] for r in rs), 4),
                "advantage_ci95_by_day": cluster_ci(rs, "diff_all"),
                "share_of_trades_better_than_their_average": round(mean(r["diff_all"] > 0 for r in rs), 3)}

    res = {
        "dates": [start, end],
        "lookahead_audit": {"trades_checked": len(rows), "failures": audit_fail},
        "all_minutes": block(rows, "all"),
        "time_matched_within_5_min": {"trades": len(near_rows),
                                      "advantage_mean": round(mean(r["diff_near"] for r in near_rows), 4),
                                      "advantage_ci95_by_day": cluster_ci(near_rows, "diff_near")},
        "halves": [block([r for r in rows if r["day"] < half], f"before {half}"),
                   block([r for r in rows if r["day"] >= half], f"from {half}")],
        "direction": [block([r for r in rows if r["direction"] == k], k) for k in ("long", "short")],
        "placebo_triggers_all_candidates": {k: {"trades": len(v), "mean_net": round(mean(x["net"] for x in v), 4),
                                                "ci95_by_day": cluster_ci(v, "net")} for k, v in placebo.items()},
        "entry_minute_curve_mean_net": {f"10:{5 * k:02d}-10:{5 * k + 4:02d}": round(mean(v), 4) for k, v in sorted(minute_curve.items())},
        "rows": rows,
    }
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
