"""RULES_v3 section 1: download the v3 data (resumable; everything cached in data/v3/, which is gitignored).

    PYTHONPATH=src python3 research/v3_download.py

1. Daily bars, split- and dividend-adjusted, 2015-01-02 to 2025-06-30, active and delisted common stocks
   (kept only if the stock ever reached the size the top-500 universe could need).
2. Cash-dividend ex-dates (Alpaca corporate actions).
3. Earnings dates: SEC 8-K filings listing Item 2.02, via SEC's ticker-to-CIK map.
Writes results/v3_data_report.json (coverage only, no returns).
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from ips import universe  # noqa: E402
from ips.run_thesis import utc  # noqa: E402

START, END = "2015-01-02", "2025-06-30"
ROOT = REPO / "data" / "v3"
MIN_ADV, MIN_PX = 25e6, 5.0          # loose keep-filter; the top-500 rule is applied later, day by day
SEC_UA = "Intraday-Pullback-Study research isaacdanielg0009-tech@users.noreply.github.com"


def _rd(p):
    with gzip.open(p, "rt") as fh:
        return json.load(fh)


def _wr(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as fh:
        json.dump(obj, fh)
    tmp.replace(p)


def ever_big(rows) -> bool:
    run = 0.0
    for i, r in enumerate(rows):
        run += r[4] * r[5]
        if i >= 20:
            run -= rows[i - 20][4] * rows[i - 20][5]
        if i >= 19 and r[4] >= MIN_PX and run / 20 >= MIN_ADV:
            return True
    return False


def assets(api):
    cached = REPO / "data" / "hist" / "assets.json.gz"
    if cached.exists():
        return _rd(cached)
    p = ROOT / "assets.json.gz"
    if not p.exists():
        a = api.assets("active") + api.assets("inactive")
        _wr(p, [x for x in a if universe.is_common_stock(x)])
    return _rd(p)


def daily(api, syms, log=print):
    p = ROOT / "daily.json.gz"
    if p.exists():
        return _rd(p)
    keep, part = {}, ROOT / "daily_parts"
    part.mkdir(parents=True, exist_ok=True)
    allsyms = sorted(set(syms) | {"SPY"})
    for i in range(0, len(allsyms), 200):
        f = part / f"{i:06d}.json.gz"
        if not f.exists():
            got = api.bars(allsyms[i:i + 200], "1Day", utc(START, 0, 0), utc(END, 23, 0), adjustment="all")
            chunk = {}
            for s, rows in got.items():
                rows = [[b["t"][:10], b["o"], b["h"], b["l"], b["c"], b["v"]] for b in sorted(rows, key=lambda b: b["t"])]
                if s == "SPY" or ever_big(rows):
                    chunk[s] = rows
            _wr(f, chunk)
        keep.update(_rd(f))
        log(f"  daily: {min(i + 200, len(allsyms))}/{len(allsyms)} symbols, {len(keep)} kept")
    _wr(p, keep)
    return keep


def dividends(api, syms, log=print):
    p = ROOT / "dividends.json"
    if p.exists():
        return json.loads(p.read_text())
    out, errors = {}, 0
    for i in range(0, len(syms), 100):
        try:
            got = api.cash_dividends(syms[i:i + 100], "2014-01-01", END)
            for s, ds in got.items():
                out.setdefault(s, []).extend(ds)
        except Exception as e:  # coverage is reported, not hidden
            errors += 1
            log(f"  dividends: batch {i} failed: {e}")
    out = {s: sorted(set(d for d in ds if d <= END)) for s, ds in out.items()}
    p.write_text(json.dumps({"_errors": errors, **out}))
    return json.loads(p.read_text())


def earnings(syms, log=print):
    p = ROOT / "earnings.json"
    if p.exists():
        return json.loads(p.read_text())
    import requests
    ses = requests.Session()
    ses.headers.update({"User-Agent": SEC_UA, "Accept-Encoding": "gzip, deflate"})

    status = {}

    def get(url):
        for k in range(4):
            time.sleep(0.15)                      # SEC asks for at most 10 requests a second
            r = ses.get(url, timeout=30)
            status["last"] = r.status_code
            if r.status_code == 200:
                return r.json()
            if r.status_code in (403, 429, 500, 502, 503):
                time.sleep(2 ** k)
                continue
            return None
        return None

    tick = get("https://www.sec.gov/files/company_tickers.json") or {}
    if not tick:
        # Don't cache an empty result: the 2026-12-20 run did, and every stock came back with no earnings dates.
        raise RuntimeError(f"SEC ticker map unavailable (HTTP {status.get('last')}); earnings dates not fetched")
    cik = {v["ticker"].upper().replace("-", "."): int(v["cik_str"]) for v in tick.values()}
    out, unmatched = {}, []
    for n, s in enumerate(syms):
        c = cik.get(s)
        if not c:
            unmatched.append(s)
            continue
        sub = get(f"https://data.sec.gov/submissions/CIK{c:010d}.json")
        if not sub:
            unmatched.append(s)
            continue
        dates = []

        def take(block):
            for form, d, items in zip(block.get("form", []), block.get("filingDate", []), block.get("items", [])):
                if form in ("8-K", "8-K/A") and "2.02" in (items or "") and "2014-01-01" <= d <= END:
                    dates.append(d)

        take(sub.get("filings", {}).get("recent", {}))
        for extra in sub.get("filings", {}).get("files", []):
            if extra.get("filingTo", "9999") >= "2014-01-01":
                more = get(f"https://data.sec.gov/submissions/{extra['name']}")
                if more:
                    take(more)
        out[s] = sorted(set(dates))
        if n % 100 == 0:
            log(f"  earnings: {n}/{len(syms)} symbols")
    if not out:
        raise RuntimeError(f"no earnings dates for any symbol (last SEC HTTP {status.get('last')}); not caching")
    p.write_text(json.dumps({"_unmatched": unmatched, **out}))
    return json.loads(p.read_text())


def main():
    from ips.alpaca_data import Client
    api = Client()
    ROOT.mkdir(parents=True, exist_ok=True)
    a = assets(api)
    d = daily(api, [x["symbol"] for x in a])
    syms = sorted(s for s in d if s != "SPY")
    print(f"{len(syms)} stocks kept; fetching dividends and earnings dates")
    div = dividends(api, syms)
    ern = earnings(syms)
    rep = {"window": [START, END], "symbols_kept": len(syms),
           "spy_days": len(d.get("SPY", [])),
           "dividends": {"symbols_with_any": sum(1 for s in syms if div.get(s)), "batch_errors": div.get("_errors", 0)},
           "earnings": {"symbols_with_any": sum(1 for s in syms if ern.get(s)),
                        "unmatched_to_sec": len(ern.get("_unmatched", []))}}
    (REPO / "results").mkdir(exist_ok=True)
    (REPO / "results" / "v3_data_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
