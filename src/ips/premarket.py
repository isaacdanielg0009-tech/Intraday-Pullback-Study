"""RULES.md section 2 inputs: pre-market features from 15-minute bars, 04:00 to 08:44 ET.

The cutoff guard follows Quant-Me Model 1.3.1's premarket builder: any bar that starts at or after
the cutoff is refused rather than silently used, so no later data can leak into the thesis.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
START, CUTOFF = time(4, 0), time(8, 45)   # last usable 15-min bar starts 08:30


class LookAheadError(ValueError):
    pass


@dataclass
class Premarket:
    symbol: str
    gap_pct: float | None
    dollar_vol: float
    bars: int


def bar_time(b) -> datetime:
    return datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)


def features(symbol: str, bars: list[dict], prior_close: float, day: str, strict=True) -> Premarket:
    use = []
    for b in bars:
        t = bar_time(b)
        if t.date().isoformat() != day:
            continue
        if t.time() >= CUTOFF:
            if strict:
                raise LookAheadError(f"{symbol}: bar at {t.time()} is past the {CUTOFF} cutoff")
            continue
        if t.time() >= START:
            use.append(b)
    use.sort(key=lambda b: b["t"])
    dv = sum(b.get("vw", b["c"]) * b["v"] for b in use)
    gap = (use[-1]["c"] / prior_close - 1) * 100 if use and prior_close else None
    return Premarket(symbol, gap, dv, len(use))


def relative(today: float, history: list[float]) -> float | None:
    """Today's pre-market dollar volume / mean of up to 20 prior days. None until 20 days exist."""
    h = [x for x in history[-20:] if x is not None]
    if len(h) < 20:
        return None
    m = sum(h) / 20
    return today / m if m > 0 else None
