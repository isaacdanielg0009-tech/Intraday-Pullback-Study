"""H8, exactly as pre-registered in ideas/H8_five_cent_race.md.

    PYTHONPATH=src python3 research/h8_race.py [--data ~/Downloads/"Enrac Edocat"/data/trading_data]

Finds events in local SPY 1-minute bars, downloads SPY trades for the 5 minutes after each
(cached in data/h8/, resumable), and writes results/h8_five_cent_race.json.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from ips.premarket import ET  # noqa: E402

START, END = "2026-01-02", "2026-05-29"
FIRST_M, LAST_M, MAX_PER_TYPE, WINDOW_S, TICK = 30, 360, 10, 300, 0.05
EXCLUDE = {"I", "W", "Z", "T", "U", "4"}      # odd lot, average price, out of sequence, extended hours, derivatively priced
Z = 2.394                                      # two-sided 98.33%


def load_day(data: Path, day: str):
    bars = {}
    with gzip.open(data / "dev" / "days" / f"{day}.csv.gz", "rt") as fh:
        for line in fh:
            if line.startswith("SPY,"):
                _, _, m, o, h, l, c, v = line.rstrip().split(",")
                bars[int(m)] = (float(o), float(h), float(l), float(c), float(v))
    return bars


def events(day: str, bars: dict, prev: dict, rng: random.Random) -> list[dict]:
    out = {"E1": [], "E2": [], "E3": [], "E0": []}
    if 0 not in bars:
        return []
    o0 = bars[0][0]
    pv = vv = rsum = 0.0
    n = 0
    ph = max(b[1] for b in prev.values()) if prev else None
    pl = min(b[2] for b in prev.values()) if prev else None
    touched_h = touched_l = False
    for m in range(390):
        b = bars.get(m)
        if not b:
            continue
        o, h, l, c, v = b
        pv += (h + l + c) / 3 * v
        vv += v
        w = pv / vv
        avg_rng = rsum / n if n else None
        rsum += h - l
        n += 1
        if not (FIRST_M <= m <= LAST_M):
            if ph is not None:
                touched_h |= h >= ph
                touched_l |= l <= pl
            continue
        trend = 1 if c > o0 else -1
        if l <= w <= h and (c - w) * trend > 0:
            out["E1"].append((m, trend))
        if avg_rng and (h - l) >= 2 * avg_rng and abs(c - o) >= 0.7 * (h - l) and c != o:
            out["E2"].append((m, 1 if c > o else -1))
        if ph is not None:
            if not touched_h and h >= ph:
                out["E3"].append((m, -1))
            if not touched_l and l <= pl:
                out["E3"].append((m, 1))
            touched_h |= h >= ph
            touched_l |= l <= pl
    for m in sorted(rng.sample(range(FIRST_M, LAST_M + 1), 10)):
        out["E0"].append((m, rng.choice((1, -1))))
    rows = []
    for k, evs in out.items():
        for m, d in evs[:MAX_PER_TYPE]:
            t0 = datetime.fromisoformat(f"{day}T09:30:00").replace(tzinfo=ET) + timedelta(minutes=m + 1)
            rows.append({"day": day, "type": k, "minute": m, "dir": d, "t0": t0.astimezone(timezone.utc).isoformat()})
    return rows


def race(trades: list[dict], d: int) -> str:
    use = [t for t in trades if not (set(t.get("c") or []) & EXCLUDE)]
    if not use:
        return "no_data"
    p0 = use[0]["p"]
    for t in use[1:]:
        if (t["p"] - p0) * d >= TICK - 1e-9:
            return "win"
        if (t["p"] - p0) * d <= -TICK + 1e-9:
            return "loss"
    return "unresolved"


def wilson(k, n, z=Z):
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(100 * (mid - half), 1), round(100 * (mid + half), 1)


def fetch(api, ev, cache: Path):
    f = cache / f"{ev['day']}_{ev['type']}_{ev['minute']}.json.gz"
    if f.exists():
        with gzip.open(f, "rt") as fh:
            return json.load(fh)
    t0 = datetime.fromisoformat(ev["t0"])
    params = {"symbols": "SPY", "start": t0.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "end": (t0 + timedelta(seconds=WINDOW_S)).strftime("%Y-%m-%dT%H:%M:%SZ"), "feed": "sip", "limit": 10000}
    rows = []
    while True:
        j = api.get("https://data.alpaca.markets/v2/stocks/trades", params)
        rows += [{"t": x["t"], "p": x["p"], "c": x.get("c")} for x in (j.get("trades") or {}).get("SPY", [])]
        tok = j.get("next_page_token")
        if not tok:
            break
        params = {**params, "page_token": tok}
    f.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(f, "wt") as fh:
        json.dump(rows, fh)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path.home() / "Downloads" / "Enrac Edocat" / "data" / "trading_data"))
    a = ap.parse_args(argv)
    data = Path(a.data)
    from ips.alpaca_data import Client
    api = Client()
    days = sorted(p.name[:10] for p in (data / "dev" / "days").glob("*.csv.gz"))
    test = [d for d in days if START <= d <= END]
    rng = random.Random(8)
    evs = []
    for d in test:
        i = days.index(d)
        evs += events(d, load_day(data, d), load_day(data, days[i - 1]) if i else {}, rng)
    print(f"{len(test)} days, {len(evs)} events")
    res = {k: {"win": 0, "loss": 0, "unresolved": 0, "no_data": 0} for k in ("E0", "E1", "E2", "E3")}
    for n, ev in enumerate(evs):
        res[ev["type"]][race(fetch(api, ev, REPO / "data" / "h8"), ev["dir"])] += 1
        if n % 200 == 0:
            print(f"  {n}/{len(evs)}")
    out = {"dates": [START, END], "days": len(test)}
    for k, r in res.items():
        n = r["win"] + r["loss"]
        lo, hi = wilson(r["win"], n)
        out[k] = {**r, "resolved": n, "win_rate_pct": round(100 * r["win"] / n, 1) if n else None,
                  "ci98_33_pct": [lo, hi], "predictable": bool(lo is not None and lo > 50 and k != "E0"),
                  "tradeable_5c_scalp": bool(lo is not None and lo >= 66.5 and k != "E0")}
    (REPO / "results").mkdir(exist_ok=True)
    (REPO / "results" / "h8_five_cent_race.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
