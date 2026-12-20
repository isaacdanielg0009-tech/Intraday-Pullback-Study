import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ips import premarket, thesis, universe  # noqa: E402
from ips.premarket import ET  # noqa: E402
from ips.run_thesis import run, utc  # noqa: E402

DAY = "2026-12-28"


def daily_rows(n, close, vol, end=DAY):
    d0 = date.fromisoformat(end)
    return [{"t": f"{(d0 - timedelta(days=n - i)).isoformat()}T05:00:00Z", "o": close, "h": close * 1.02,
             "l": close * 0.98, "c": close, "v": vol} for i in range(n)]


def pm_bar(day, hh, mm, c, v):
    t = datetime.fromisoformat(f"{day}T{hh:02d}:{mm:02d}:00").replace(tzinfo=ET)
    return {"t": t.astimezone().isoformat(), "c": c, "vw": c, "v": v}


def test_common_stock_filter():
    ok = {"symbol": "NVDA", "name": "NVIDIA Corporation Common Stock", "exchange": "NASDAQ", "class": "us_equity"}
    adr = {"symbol": "TSM", "name": "Taiwan Semiconductor American Depositary Shares", "exchange": "NYSE"}
    assert universe.is_common_stock(ok) and universe.is_common_stock(adr)
    for bad in [{"symbol": "SPY", "name": "SPDR S&P 500 ETF Trust", "exchange": "ARCA"},
                {"symbol": "TQQQ", "name": "ProShares UltraPro QQQ", "exchange": "NASDAQ"},
                {"symbol": "ABCW", "name": "ABC Corp Warrants", "exchange": "NASDAQ"},
                {"symbol": "BRK.B", "name": "Berkshire Hathaway Class B", "exchange": "NYSE"},
                {"symbol": "XYZP", "name": "XYZ Inc 6% Series A Preferred Depositary Shares", "exchange": "NYSE"}]:
        assert not universe.is_common_stock(bad), bad


def test_universe_ignores_test_day_and_applies_floors():
    assets = [{"symbol": s, "name": f"{s} Inc", "exchange": "NYSE"} for s in ("BIG", "CHEAP", "THIN", "NEW")]
    daily = {"BIG": daily_rows(80, 50, 2e6) + daily_rows(1, 1, 1, end="2026-12-29"),
             "CHEAP": daily_rows(80, 5, 50e6), "THIN": daily_rows(80, 50, 1e5), "NEW": daily_rows(30, 50, 2e6)}
    u = universe.build(assets, daily, DAY)
    assert list(u) == ["BIG"] and u["BIG"].prior_close == 50
    assert u["BIG"].atr14 == pytest.approx(2.0)


def test_premarket_refuses_bars_past_cutoff():
    bars = [pm_bar(DAY, 4, 0, 102, 1000), pm_bar(DAY, 8, 30, 103, 1000), pm_bar(DAY, 8, 45, 110, 1000)]
    with pytest.raises(premarket.LookAheadError):
        premarket.features("X", bars, 100, DAY)
    f = premarket.features("X", bars, 100, DAY, strict=False)
    assert f.gap_pct == pytest.approx(3.0) and f.bars == 2


def test_relative_needs_20_days():
    assert premarket.relative(10, [5] * 19) is None
    assert premarket.relative(10, [5] * 25) == pytest.approx(2.0)


def test_rules_arm_thresholds_and_ranking():
    P = premarket.Premarket
    pm = {"A": P("A", 3.0, 5e6, 10), "B": P("B", -4.0, 5e6, 10), "C": P("C", 1.5, 9e6, 10),
          "D": P("D", 5.0, 1e6, 10), "E": P("E", 2.5, 5e6, 10)}
    rv = {"A": 3.0, "B": 6.0, "C": 9.0, "D": 9.0, "E": 1.5}
    c = thesis.rules_arm(pm, rv)
    assert [(x.ticker, x.direction) for x in c] == [("B", "short"), ("A", "long")]


def test_human_picks_parse_and_cap():
    text = "# my picks\nNVDA long: held VWAP twice premarket\nAMD short - weak open\nZZZZ long: x\nAAPL long: a\nMSFT long: b\nbad line"
    picks, probs = thesis.parse_human(text, {"NVDA", "AMD", "AAPL", "MSFT"})
    assert [p[0] for p in picks] == ["NVDA", "AMD", "AAPL"]
    assert any("ZZZZ" in p for p in probs) and any("MSFT" in p for p in probs) and any("bad line" in p for p in probs)


class FakeAPI:
    def __init__(self):
        self.calls = []

    def assets(self):
        return [{"symbol": "GAPR", "name": "Gapper Inc", "exchange": "NASDAQ"},
                {"symbol": "FLAT", "name": "Flat Corp", "exchange": "NYSE"}]

    def bars(self, symbols, tf, start, end, feed="sip", chunk=200):
        self.calls.append((tf, start, end))
        out = {}
        if tf == "1Day":
            for s in symbols:
                out[s] = daily_rows(90, 100, 1e6)
        elif start == utc(DAY, 4, 0):  # today's pre-market
            out = {"GAPR": [pm_bar(DAY, 4, 0, 104, 30000), pm_bar(DAY, 8, 30, 105, 20000)],
                   "FLAT": [pm_bar(DAY, 8, 30, 100.5, 1000)], "SPY": [pm_bar(DAY, 8, 30, 101, 1)],
                   "QQQ": [pm_bar(DAY, 8, 30, 99, 1)]}
        else:  # backfill: 25 prior days of small pre-market volume
            for s in symbols:
                out[s] = [pm_bar((date.fromisoformat(DAY) - timedelta(days=k)).isoformat(), 7, 0, 100, 2000)
                          for k in range(1, 26)]
        return out

    def news(self, symbols, start, end):
        return [{"headline": "Gapper raises guidance"}]


def test_run_writes_thesis(tmp_path):
    (tmp_path / "logs" / "human").mkdir(parents=True)
    (tmp_path / "logs" / "human" / f"{DAY}.txt").write_text("FLAT short: fading the open\n")
    api = FakeAPI()
    p = run(api, tmp_path, DAY, tmp_path / "data" / "pm.json", datetime(2026, 12, 28, 9, 1, tzinfo=ET))
    j = json.loads(p.with_suffix(".json").read_text())
    assert [(c["ticker"], c["arm"], c["direction"]) for c in j["candidates"]] == [
        ("GAPR", "rules", "long"), ("GAPR", "rules_news", "long"), ("FLAT", "human", "short")]
    assert j["candidates"][0]["gap_pct"] == 5.0 and j["candidates"][0]["headlines"] == 1
    assert j["market"] == {"SPY": 1.0, "QQQ": -1.0}
    md = p.read_text()
    assert "## Rules arm, v1 (1)" in md and "## News arm, v2 (1)" in md and "fading the open" in md
    # every daily request ends before the test day, so no same-day data enters the universe
    assert all(end <= utc(DAY, 0, 0) for tf, _, end in api.calls if tf == "1Day")
    cache = json.loads((tmp_path / "data" / "pm.json").read_text())
    assert DAY in cache["GAPR"]


def test_news_arm_filters_before_ranking():
    C = thesis.Candidate
    passing = [C(f"S{i}", "rules", "long", 3, 5e6, 20 - i, headlines=(1 if i % 2 else 0)) for i in range(14)]
    passing[1].extra["news_ok"] = False          # lookup failed: excluded even if counted
    v2 = thesis.news_arm(passing)
    assert [c.ticker for c in v2] == ["S3", "S5", "S7", "S9", "S11", "S13"]
    assert all(c.arm == "rules_news" for c in v2) and passing[3].arm == "rules"
