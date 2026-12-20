"""RULES.md sections 3-6: entry signal, fill, exits and costs, on 1-minute bars.

Pure functions, so the forward test and the backtest use exactly the same code.
Minute index m = minutes since 09:30 ET (m=30 is the 10:00 bar, m=150 the 12:00 bar).
"""
from __future__ import annotations

from dataclasses import dataclass

FIRST, LAST, TIME_EXIT = 30, 74, 150
LEG, TOUCH, BROKEN, RVOL = 0.25, 0.10, 0.50, 1.5
TARGET, STOP = 0.50, 0.30
SLIP, BORROW = 0.0005, 0.0001
NOTIONAL, MAX_PER_ARM = 10_000.0, 5


@dataclass
class Bar:
    m: int
    o: float
    h: float
    l: float
    c: float
    v: float
    vw: float


def cum_profile(days: list[dict[int, Bar]]) -> list[float] | None:
    """Average cumulative volume by minute over exactly the last 20 sessions given."""
    if len(days) < 20:
        return None
    tot = [0.0] * 390
    for bars in days[-20:]:
        c = 0.0
        for m in range(390):
            if m in bars:
                c += bars[m].v
            tot[m] += c
    return [x / 20 for x in tot]


@dataclass
class Scan:
    signal_m: int | None = None
    status: str = "waiting"      # waiting | signal | broken | no_signal | no_volume_profile
    vwap: float | None = None


def scan(bars: dict[int, Bar], direction: int, atr: float, prof: list[float] | None, upto: int) -> Scan:
    """Evaluate completed bars 0..upto. direction +1 long, -1 short."""
    if prof is None:
        return Scan(status="no_volume_profile")
    pv = vv = cum = 0.0
    leg = broken = False
    for m in range(min(upto, LAST) + 1):
        b = bars.get(m)
        if b is None:
            continue
        pv += b.vw * b.v
        vv += b.v
        cum += b.v
        vwap = pv / vv if vv else b.c
        if m >= FIRST and leg and not broken:
            touch = b.l <= vwap + TOUCH * atr if direction > 0 else b.h >= vwap - TOUCH * atr
            side = b.c > vwap if direction > 0 else b.c < vwap
            active = prof[m] > 0 and cum / prof[m] >= RVOL
            if touch and side and active:
                return Scan(m, "signal", vwap)
        if (vwap - b.c) * direction > BROKEN * atr:
            broken = True
        if (b.c - vwap) * direction >= LEG * atr:
            leg = True
    if broken:
        return Scan(status="broken")
    return Scan(status="no_signal" if upto >= LAST else "waiting")


def next_bar(bars: dict[int, Bar], m: int, upto: int) -> Bar | None:
    for k in range(m + 1, upto + 1):
        if k in bars:
            return bars[k]
    return None


@dataclass
class Trade:
    entry_m: int
    raw_entry: float
    entry: float
    target: float
    stop: float
    exit_m: int | None = None
    raw_exit: float | None = None
    exit: float | None = None
    reason: str | None = None


def open_trade(bar: Bar, direction: int, atr: float) -> Trade:
    e = bar.o * (1 + SLIP * direction)
    return Trade(bar.m, bar.o, e, e + direction * TARGET * atr, e - direction * STOP * atr)


def manage(t: Trade, bars: dict[int, Bar], direction: int, upto: int) -> Trade:
    """Advance the trade through completed bars up to `upto`. Sets exit fields once known."""
    if t.exit is not None:
        return t
    for m in range(t.entry_m, min(upto, TIME_EXIT) + 1):
        b = bars.get(m)
        if b is None:
            continue
        if m >= TIME_EXIT:
            return _close(t, m, b.o, "time", direction)
        lo_hit = b.l <= t.stop if direction > 0 else b.h >= t.stop
        hi_hit = b.h >= t.target if direction > 0 else b.l <= t.target
        if lo_hit:  # stop checked first: if both touch in one bar, assume the stop
            gapped = (b.o < t.stop) if direction > 0 else (b.o > t.stop)
            return _close(t, m, b.o if (gapped and m > t.entry_m) else t.stop, "stop", direction)
        if hi_hit:
            gapped = (b.o > t.target) if direction > 0 else (b.o < t.target)
            return _close(t, m, b.o if (gapped and m > t.entry_m) else t.target, "target", direction)
    return t


def _close(t: Trade, m: int, px: float, reason: str, direction: int) -> Trade:
    t.exit_m, t.raw_exit, t.reason = m, px, reason
    t.exit = px * (1 - SLIP * direction)
    return t


def result(t: Trade, direction: int) -> dict:
    """Per-trade result on the fixed $10,000 unit, after costs."""
    gross = (t.raw_exit / t.raw_entry - 1) * direction
    net = (t.exit / t.entry - 1) * direction - (BORROW if direction < 0 else 0.0)
    return {"gross_pct": round(gross * 100, 4), "net_pct": round(net * 100, 4), "net_usd": round(net * NOTIONAL, 2)}


def minute_of(ts_et) -> int:
    return (ts_et.hour - 9) * 60 + ts_et.minute - 30
