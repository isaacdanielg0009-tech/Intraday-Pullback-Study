"""Full historical backtest of RULES v1 from Alpaca data (RULES section 8).

    PYTHONPATH=src python3 research/full_backtest.py [--start 2023-01-03] [--end 2025-06-30]
    PYTHONPATH=src python3 research/full_backtest.py --merge

The in-sample period ends 2025-06-30. The out-of-sample run (2025-07-01 to 2026-11-30) is refused
until results/backtest_insample_v1.md is committed, and it is meant to be run exactly once.
Resumable: finished days are kept in data/hist/out/ and skipped on the next run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from ips import backtest, metrics  # noqa: E402
from ips.alpaca_data import Client  # noqa: E402
from ips.history import History  # noqa: E402

IN_SAMPLE = ("2023-01-03", "2025-06-30")
OUT_OF_SAMPLE = ("2025-07-01", "2026-11-30")


def committed(path: str) -> bool:
    r = subprocess.run(["git", "-C", str(REPO), "ls-files", "--error-unmatch", path], capture_output=True)
    return r.returncode == 0


def run(api, root: Path, start: str, end: str, reps: int, log=print):
    h = History(api, root, start, end, log)
    assets = h.assets()
    daily = h.daily()
    h.index(daily, assets)
    spy_days = sorted({r[0] for r in daily["SPY"] if r[0] <= end})
    test = [d for d in spy_days if d >= start]
    warm = [d for d in spy_days if d < start][-20:]
    pm_hist = {}
    for d in warm:
        h.pm_step(d, pm_hist)
    out = root / "out"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for i, day in enumerate(test):
        f = out / f"{day}.json"
        if f.exists():
            h.pm_step(day, pm_hist)        # keep the pre-market history moving
            continue
        d = h.build_day(day, spy_days, pm_hist)
        trades = backtest.run_day(d)
        rb = backtest.RandomBenchmark(reps, seed=int(day.replace("-", "")))
        same = backtest.RandomBenchmark(reps, seed=int(day.replace("-", "")) + 1, same_candidates=True)
        if d["pool"]:
            rb.add_day(d, trades)
        same.add_day(d, trades)
        f.write_text(json.dumps({"day": day, "universe": d["universe"], "candidates": len(d["cands"]),
                                 "trades": trades, "rb": [rb.sums, rb.counts], "same": [same.sums, same.counts]}))
        el = time.time() - t0
        log(f"{day}  universe {d['universe']:4d}  candidates {len(d['cands']):2d}  trades {len(trades)}  "
            f"[{i + 1}/{len(test)}, {el / 60:.0f} min]")


def merge(root: Path, start: str, end: str, out_json: Path):
    files = sorted(p for p in (root / "out").glob("*.json") if start <= p.stem <= end)
    P = [json.loads(p.read_text()) for p in files]
    trades = [t for p in P for t in p["trades"]]
    reps = len(P[0]["rb"][0])

    def means(k):
        s = [sum(p[k][0][r] for p in P) for r in range(reps)]
        c = [sum(p[k][1][r] for p in P) for r in range(reps)]
        return [a / b for a, b in zip(s, c) if b]

    import gzip
    with gzip.open(root / "daily.json.gz", "rt") as fh:
        spy = json.load(fh)["SPY"]
    first = [r[3] for r in spy if r[0] < P[0]["day"]][-1]
    last = [r[3] for r in spy if r[0] <= P[-1]["day"]][-1]
    summ = metrics.summary(trades)
    summ["strategy_return_on_10k_pct"] = round(summ.get("total_net_usd", 0) / 100, 2)
    summ["spy_buy_hold_pct"] = round((last / first - 1) * 100, 2)
    rb, same = means("rb"), means("same")
    res = {"kind": "full backtest, RULES v1", "first_day": P[0]["day"], "last_day": P[-1]["day"], "days": len(P),
           "median_universe": sorted(p["universe"] for p in P)[len(P) // 2],
           "days_with_candidates": sum(1 for p in P if p["candidates"]), "summary": summ,
           "random_entry": {"mean_of_runs_pct": round(sum(rb) / len(rb), 4) if rb else None,
                            "p_value": metrics.p_value(summ.get("expectancy_pct", 0), rb), "runs": len(rb)},
           "random_time_same_candidates": {"mean_of_runs_pct": round(sum(same) / len(same), 4) if same else None,
                                           "p_value": metrics.p_value(summ.get("expectancy_pct", 0), same), "runs": len(same)},
           "breakdowns": metrics.standard_breakdowns(trades), "trades": trades}
    out_json.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "trades"}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=IN_SAMPLE[0])
    ap.add_argument("--end", default=IN_SAMPLE[1])
    ap.add_argument("--out-of-sample", action="store_true")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    if a.out_of_sample:
        if not committed("results/backtest_insample_v1.md"):
            raise SystemExit("Refused: commit the in-sample report (results/backtest_insample_v1.md) first.")
        a.start, a.end, name = *OUT_OF_SAMPLE, "outsample"
    else:
        if a.end > IN_SAMPLE[1]:
            raise SystemExit("Refused: dates after 2025-06-30 are out-of-sample. Use --out-of-sample.")
        name = "insample"
    root = REPO / "data" / "hist"
    if a.merge:
        merge(root, a.start, a.end, REPO / "results" / f"backtest_{name}_v1.json")
    else:
        run(Client(), root, a.start, a.end, a.reps)
        print("Finished. Now run with --merge.")


if __name__ == "__main__":
    main()
