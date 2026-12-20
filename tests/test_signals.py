import csv
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ips import options, signals  # noqa: E402
from ips.premarket import ET  # noqa: E402
from ips.run_signals import Day  # noqa: E402

B = signals.Bar
DAY = "2026-12-28"
FLAT_PROF = [100.0 * (m + 1) for m in range(390)]   # 100 shares a minute on average


def path_bars(prices, vol=1000):
    """Bars whose open is the previous close, high/low 0.05 around the open/close."""
    out, prev = {}, prices[0]
    for m, c in enumerate(prices):
        o = prev
        out[m] = B(m, o, max(o, c) + 0.05, min(o, c) - 0.05, c, vol, (o + c) / 2)
        prev = c
    return out


def pullback_day():
    up = [100 + 0.05 * m for m in range(30)]            # 100 -> 101.45 by 09:59 (leg away from VWAP)
    down = [101.45 - 0.12 * k for k in range(1, 6)]     # pull back toward VWAP 10:00-10:04
    hold = [down[-1] + 0.02]                             # touch bar closes back above VWAP
    rally = [hold[-1] + 0.1 * k for k in range(1, 40)]   # then continue up
    return path_bars(up + down + hold + rally + [hold[-1] + 4] * 200)


def test_signal_requires_leg_first():
    flat = path_bars([100.0] * 120)
    s = signals.scan(flat, +1, 2.0, FLAT_PROF, 389)
    assert s.status == "no_signal"


def test_pullback_signal_and_target():
    bars = pullback_day()
    s = signals.scan(bars, +1, 2.0, FLAT_PROF, 389)
    assert s.status == "signal" and signals.FIRST <= s.signal_m <= signals.LAST
    nb = signals.next_bar(bars, s.signal_m, 389)
    t = signals.manage(signals.open_trade(nb, +1, 2.0), bars, +1, 389)
    assert t.reason == "target" and t.exit_m > t.entry_m
    r = signals.result(t, +1)
    assert r["net_pct"] < r["gross_pct"]                 # costs applied


def test_no_signal_without_volume():
    s = signals.scan(pullback_day(), +1, 2.0, [1e9] * 390, 389)
    assert s.status == "no_signal"


def test_stop_wins_when_both_touched_in_one_bar():
    t = signals.Trade(10, 100, 100, 101, 99)
    bars = {10: B(10, 100, 100.2, 99.9, 100, 1, 100), 11: B(11, 100, 101.5, 98.5, 100, 1, 100)}
    t = signals.manage(t, bars, +1, 389)
    assert t.reason == "stop" and t.raw_exit == 99


def test_stop_gap_through_fills_at_open_and_time_exit():
    t = signals.manage(signals.Trade(10, 100, 100, 101, 99), {10: B(10, 100, 100, 100, 100, 1, 100), 11: B(11, 97, 97, 96, 96, 1, 96)}, +1, 389)
    assert t.reason == "stop" and t.raw_exit == 97
    bars = {m: B(m, 100, 100.1, 99.9, 100, 1, 100) for m in range(10, 160)}
    t = signals.manage(signals.Trade(10, 100, 100, 101, 99), bars, +1, 389)
    assert t.reason == "time" and t.exit_m == 150


def test_short_mirror():
    up_bars = pullback_day()
    mirror = {m: B(m, 200 - b.o, 200 - b.l, 200 - b.h, 200 - b.c, b.v, 200 - b.vw) for m, b in up_bars.items()}
    s = signals.scan(mirror, -1, 2.0, FLAT_PROF, 389)
    assert s.status == "signal"
    t = signals.manage(signals.open_trade(signals.next_bar(mirror, s.signal_m, 389), -1, 2.0), mirror, -1, 389)
    assert t.reason == "target" and signals.result(t, -1)["net_pct"] > 0


def test_options_choose_and_close():
    snaps = {
        "XYZ261228C00100000": {"latestQuote": {"bp": 1.0, "ap": 1.05}},   # expires today: not allowed
        "XYZ261231C00100000": {"latestQuote": {"bp": 2.0, "ap": 2.10, "t": "x"}},
        "XYZ261231C00101000": {"latestQuote": {"bp": 1.6, "ap": 1.7}},
        "XYZ261231P00100000": {"latestQuote": {"bp": 2.0, "ap": 2.1}},
    }
    occ, info = options.choose(snaps, +1, 100.2, DAY)
    assert occ == "XYZ261231C00100000" and info["qty"] == 3 and info["cost"] == pytest.approx(631.95)
    r = options.close(info, {"bp": 2.5, "t": "y"})
    assert r["net_usd"] == pytest.approx(3 * 250 - 1.95 - 631.95)
    _, bad = options.choose({"XYZ261231C00100000": {"latestQuote": {"bp": 1.0, "ap": 1.5}}}, +1, 100, DAY)
    assert bad["skip"] == "illiquid"


def iso(m):
    t = datetime.fromisoformat(f"{DAY}T09:30:00").replace(tzinfo=ET) + timedelta(minutes=m)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeAPI:
    def __init__(self, bars):
        self.bars_by_m = bars

    def bars(self, syms, tf, start, end, feed="sip", chunk=200):
        if start < f"{DAY}T":   # history for the volume profile: 20 quiet sessions
            out = []
            for k in range(1, 30):
                d = (date.fromisoformat(DAY) - timedelta(days=k)).isoformat()
                t0 = datetime.fromisoformat(f"{d}T09:30:00").replace(tzinfo=ET)
                out += [{"t": (t0 + timedelta(minutes=m)).astimezone(timezone.utc).isoformat(), "o": 1, "h": 1, "l": 1,
                         "c": 1, "v": 100, "vw": 1} for m in range(390)]
            return {"GAPR": out}
        rows = [{"t": iso(m), "o": b.o, "h": b.h, "l": b.l, "c": b.c, "v": b.v, "vw": b.vw}
                for m, b in self.bars_by_m.items() if iso(m) <= end]
        return {"GAPR": rows}

    def option_chain(self, *a):
        return {"GAPR261231C00101000": {"latestQuote": {"bp": 1.50, "ap": 1.55, "t": "q1"}}}

    def option_quote(self, c):
        return {"bp": 2.2, "t": "q2"}


def test_live_day_logs_signal_before_exit(tmp_path):
    th = tmp_path / "logs" / "thesis"
    th.mkdir(parents=True)
    (th / f"{DAY}.md").write_text("# Thesis\n")
    (th / f"{DAY}.json").write_text(json.dumps({"atr14": {"GAPR": 2.0}, "candidates": [
        {"ticker": "GAPR", "arm": "rules", "direction": "long", "pm_rvol": 5, "gap_pct": 3, "headlines": 1}]}))
    clock = {"t": datetime.fromisoformat(f"{DAY}T10:14:00").replace(tzinfo=ET)}

    def tick(_):
        clock["t"] += timedelta(minutes=1)

    day = Day(FakeAPI(pullback_day()), tmp_path, DAY, lambda: clock["t"], sleep=tick)
    day.run(poll=60)
    sig = list(csv.DictReader((tmp_path / "logs" / "signals" / f"{DAY}.csv").open()))
    trd = list(csv.DictReader((tmp_path / "logs" / "trades" / f"{DAY}.csv").open()))
    assert len(sig) == 1 and len(trd) == 1
    assert sig[0]["logged_et"] < trd[0]["logged_et"]          # signal committed before the exit is known
    logged = datetime.fromisoformat(f"{DAY}T{sig[0]['logged_et']}")
    bar = datetime.fromisoformat(sig[0]["signal_bar_et"].replace(" ", "T"))
    assert timedelta(minutes=15) < logged - bar <= timedelta(minutes=20)
    assert trd[0]["reason"] == "target" and trd[0]["opt_qty"] == "4" and float(trd[0]["opt_net_usd"]) > 0
    status = json.loads((tmp_path / "logs" / "signals" / f"{DAY}_status.json").read_text())
    assert status == {"GAPR|rules": "exited"}


def test_backtest_day_and_benchmarks():
    from ips import backtest, metrics
    bars = {"GAPR": pullback_day(), "FLAT": path_bars([50.0] * 390)}
    d = {"day": DAY, "cands": [{"ticker": "GAPR", "arm": "rules", "direction": "long", "gap_pct": 3, "pm_rvol": 4}],
         "bars": bars, "prof": {"GAPR": FLAT_PROF}, "atr": {"GAPR": 2.0, "FLAT": 1.0}, "pool": ["GAPR", "FLAT"]}
    trades = backtest.run_day(d)
    assert len(trades) == 1 and trades[0]["reason"] == "target"
    rb = backtest.RandomBenchmark(reps=50)
    rb.add_day(d, trades)
    same = backtest.RandomBenchmark(reps=50, same_candidates=True)
    same.add_day(d, trades)
    assert len(rb.means()) == 50 and len(same.means()) == 50
    s = metrics.summary(trades * 5, resamples=200)
    assert s["trades"] == 5 and s["win_rate_pct"] == 100 and s["expectancy_2x_costs_pct"] < s["expectancy_pct"]
    assert metrics.p_value(0.0, [-1, 1, 2, -2]) == 0.5
    assert set(metrics.standard_breakdowns(trades)) == {"news", "gap_size", "direction", "signal_time"}


def test_sharpe_sortino():
    from ips import metrics
    assert metrics.daily_returns([{"day": "a", "net_pct": 1.0}, {"day": "a", "net_pct": 3.0}], ["a", "b"]) == [2.0, 0.0]
    r = metrics.risk_adjusted([1.0, -0.5, 0.5, -0.5, 1.0])
    assert r["sharpe"] > 0 and r["sortino"] > r["sharpe"] and r["max_drawdown_pct"] == -0.5
    flat = metrics.risk_adjusted([0.1] * 10)
    assert flat["sharpe"] is None and flat["sortino"] is None    # no volatility, no downside
