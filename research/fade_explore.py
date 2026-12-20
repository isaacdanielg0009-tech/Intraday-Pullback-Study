"""EXPLORATORY: how do gap stocks behave intraday, and does fading the gap look worth pre-registering?

Design data only: the in-sample proxy months 2025-01-02 to 2025-06-30. Anything found here must be
written down as a separate v2 rule BEFORE it is tested on 2023-2024 (full backtest data, untouched),
then on the sealed out-of-sample period, then forward. Every variant tried is listed in the output,
so the number of looks is on the record.

usage: python3 -I fade_explore.py DATA_DIR SRC_DIR OUT.json
"""
import json, random, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proxy_backtest import iter_days  # noqa: E402

START, END = "2025-01-02", "2025-06-30"
SLIP, BORROW = 0.0005, 0.0001
ENTRIES = {"09:35": 5, "10:00": 30}
EXITS = ["12:00 time", "15:59 time", "bracket 0.5/0.5 ATR, else 15:59"]
CHECKPOINTS = {"09:35": 5, "10:00": 30, "10:30": 60, "11:00": 90, "12:00": 150, "14:00": 270, "15:59": 389}


def px_at(bars, m, field="o"):
    for k in range(m, min(m + 5, 390)):
        if k in bars:
            return getattr(bars[k], field)
    return None


def sim(bars, m_in, d, atr, exit_kind):
    """Fade trade: d is the FADE direction (+1 long, -1 short). Returns net % or None."""
    e = px_at(bars, m_in)
    if e is None:
        return None
    fill = e * (1 + SLIP * d)
    if exit_kind.startswith("bracket"):
        tgt, stp = fill + d * 0.5 * atr, fill - d * 0.5 * atr
        out = None
        for m in range(m_in, 390):
            b = bars.get(m)
            if not b:
                continue
            if (b.l <= stp) if d > 0 else (b.h >= stp):
                out = stp; break
            if (b.h >= tgt) if d > 0 else (b.l <= tgt):
                out = tgt; break
        if out is None:
            out = px_at(bars, 389, "c") or bars[max(bars)].c
    else:
        m_out = 150 if exit_kind.startswith("12:00") else 389
        out = px_at(bars, m_out, "o" if m_out == 150 else "c") or bars[max(bars)].c
    x = out * (1 - SLIP * d)
    return ((x / fill - 1) * d - (BORROW if d < 0 else 0)) * 100


def cluster_ci(rows, reps=10_000, seed=5):
    by = defaultdict(list)
    for day, v in rows:
        by[day].append(v)
    days = list(by)
    rng = random.Random(seed)
    ms = sorted(mean([x for dd in (rng.choice(days) for _ in days) for x in by[dd]]) for _ in range(reps))
    return round(ms[int(0.025 * reps)], 3), round(ms[int(0.975 * reps) - 1], 3)


def stats(rows):
    if not rows:
        return {"trades": 0}
    v = [x for _, x in rows]
    return {"trades": len(v), "days": len({d for d, _ in rows}), "mean_net_pct": round(mean(v), 3),
            "median_net_pct": round(median(v), 3), "win_rate_pct": round(100 * sum(x > 0 for x in v) / len(v), 1),
            "ci95_by_day": cluster_ci(rows),
            "mean_without_best_10_pct": round(mean(sorted(v)[:-10]), 3) if len(v) > 20 else None}


def main(data, src, out):
    sys.path.insert(0, src)
    path = defaultdict(list)          # (gap bucket) -> list of {checkpoint: signed return from open, % in GAP direction}
    trades = defaultdict(list)        # variant -> [(day, net)]
    n_cands = 0
    for d, _ in iter_days(Path(data), START, END):
        for c in d["cands"]:
            bars = d["bars"].get(c["ticker"])
            if not bars or 0 not in bars:
                continue
            n_cands += 1
            g = 1 if c["direction"] == "long" else -1
            o = bars[0].o
            bucket = "2-4%" if abs(c["gap_pct"]) < 4 else ("4-8%" if abs(c["gap_pct"]) < 8 else ">8%")
            pts = {k: round(((px_at(bars, m, "c") or o) / o - 1) * 100 * g, 3) for k, m in CHECKPOINTS.items()}
            path[bucket].append(pts)
            path["all"].append(pts)
            atr = d["atr"][c["ticker"]]
            side = "gap up" if g > 0 else "gap down"
            for en, m_in in ENTRIES.items():
                for ex in EXITS:
                    r = sim(bars, m_in, -g, atr, ex)
                    if r is None:
                        continue
                    for key in (f"fade | enter {en} | exit {ex}", f"fade | enter {en} | exit {ex} | {side}",
                                f"fade | enter {en} | exit {ex} | gap {bucket}"):
                        trades[key].append((d["day"], r))
    tariff = ("2025-04-02", "2025-04-15")
    res = {
        "design_period": [START, END], "candidates": n_cands,
        "variants_tried": len([k for k in trades if k.count("|") == 2]),
        "average_path_from_open_in_gap_direction_pct": {
            b: {k: round(mean(p[k] for p in v), 3) for k in CHECKPOINTS} | {"n": len(v)} for b, v in sorted(path.items())},
        "fade_variants": {k: stats(v) for k, v in sorted(trades.items())},
        "fade_variants_excluding_apr_2_to_15": {k: stats([(d, x) for d, x in v if not tariff[0] <= d <= tariff[1]])
                                                for k, v in sorted(trades.items()) if k.count("|") == 2},
        "by_month_10:00_close": {},
    }
    key = "fade | enter 10:00 | exit 15:59 time"
    bym = defaultdict(list)
    for dd, x in trades[key]:
        bym[dd[:7]].append((dd, x))
    res["by_month_10:00_close"] = {m: {"trades": len(v), "mean_net_pct": round(mean(x for _, x in v), 3)} for m, v in sorted(bym.items())}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
