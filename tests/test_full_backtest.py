import importlib.util
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ips.premarket import ET  # noqa: E402

spec = importlib.util.spec_from_file_location("full_backtest", ROOT / "research/full_backtest.py")
fb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fb)

DAYS = [(date(2023, 1, 2) + timedelta(days=k)) for k in range(160)]
DAYS = [d.isoformat() for d in DAYS if d.weekday() < 5]


def t_et(day, hh, mm):
    return datetime.fromisoformat(f"{day}T{hh:02d}:{mm:02d}:00").replace(tzinfo=ET).astimezone(timezone.utc).isoformat()


class Fake:
    """GAPR gaps up 5% on pre-market volume every Monday, pulls back to VWAP and rallies."""

    def assets(self, status="active"):
        if status == "inactive":
            return [{"symbol": "GONE", "name": "Gone Corp", "exchange": "NYSE"}]
        return [{"symbol": s, "name": f"{s} Inc", "exchange": "NASDAQ"} for s in ("GAPR", "CALM")] + \
               [{"symbol": "SPY", "name": "SPDR S&P 500 ETF Trust", "exchange": "ARCA"}]

    def bars(self, syms, tf, start, end, feed="sip", chunk=200):
        s0, s1 = start[:10], end[:10]
        days = [d for d in DAYS if s0 <= d <= s1]
        out = {}
        for s in syms:
            rows = []
            for d in days:
                mon = date.fromisoformat(d).weekday() == 0
                if tf == "1Day":
                    if t_et(d, 0, 0) >= end:
                        continue
                    rows.append({"t": f"{d}T05:00:00Z", "o": 100, "h": 101, "l": 99, "c": 100, "v": 1e6})
                elif tf == "15Min":
                    px, v = (105, 50000) if (s == "GAPR" and mon) else (100, 200)
                    rows.append({"t": t_et(d, 8, 30), "c": px, "vw": px, "v": v})
                else:
                    if s == "GAPR" and mon:
                        path = [105 + 0.05 * m for m in range(30)] + [106.45 - 0.12 * k for k in range(1, 6)]
                        path += [path[-1] + 0.02] + [path[-1] + 0.02 + 0.1 * k for k in range(1, 40)]
                        path += [path[-1]] * (390 - len(path))
                        vol = 5000
                    else:
                        path, vol = [100.0] * 390, 100
                    prev = path[0]
                    for m, c in enumerate(path):
                        t = datetime.fromisoformat(f"{d}T09:30:00").replace(tzinfo=ET) + timedelta(minutes=m)
                        rows.append({"t": t.astimezone(timezone.utc).isoformat(), "o": prev, "h": max(prev, c) + .05,
                                     "l": min(prev, c) - .05, "c": c, "v": vol, "vw": (prev + c) / 2})
                        prev = c
            out[s] = rows
        return out

    def news(self, syms, start, end):
        return [{"headline": "x"}]


def test_full_backtest_runs_and_merges(tmp_path):
    root = tmp_path / "hist"
    start, end = DAYS[100], DAYS[110]
    fb.run(Fake(), root, start, end, reps=20, log=lambda *a: None)
    files = sorted((root / "out").glob("*.json"))
    assert len(files) == 11
    recs = [json.loads(f.read_text()) for f in files]
    trades = [t for r in recs for t in r["v1"]["trades"]]
    assert [t["ticker"] for r in recs for t in r["v2"]["trades"]] == [t["ticker"] for t in trades]   # every gap had news
    mondays = [d for d in DAYS[100:111] if date.fromisoformat(d).weekday() == 0]
    assert {t["day"] for t in trades} == set(mondays) and all(t["ticker"] == "GAPR" for t in trades)
    assert all(t["headlines"] == 1 for t in trades)
    out = tmp_path / "res.json"
    fb.merge(root, start, end, out)
    res = json.loads(out.read_text())
    assert res["summary"]["trades"] == len(trades) and res["random_entry"]["runs"] == 20
    fb.merge(root, start, end, out, "v2")
    assert json.loads(out.read_text())["kind"] == "full backtest, RULES v2"
    # resume: a second run skips finished days and changes nothing
    fb.run(Fake(), root, start, end, reps=20, log=lambda *a: None)
    assert sorted((root / "out").glob("*.json")) == files


def test_out_of_sample_guard(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--end", "2025-07-01"])
    import pytest
    with pytest.raises(SystemExit, match="out-of-sample"):
        fb.main()
