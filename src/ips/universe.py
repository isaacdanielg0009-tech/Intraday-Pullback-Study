"""RULES.md section 1: the daily universe, built from data available before the test day only."""
from __future__ import annotations

import re
from dataclasses import dataclass

EXCHANGES = {"NYSE", "NASDAQ", "AMEX"}  # Alpaca calls NYSE American "AMEX". NYSE Arca (mostly ETFs) is left out.
MIN_PRICE, MIN_ADV, MIN_HISTORY = 10.0, 50e6, 60

# Names that mark a fund, note or non-common security. Matched as whole words, case-insensitive.
# ADRs ("American Depositary Shares") are kept unless they also say "Preferred".
EXCLUDE_WORDS = [
    "ETF", "ETN", "ETP", "Fund", "iShares", "SPDR", "ProShares", "Direxion", "Leveraged", "Inverse",
    "2X", "3X", "Warrant", "Warrants", "Unit", "Units",
    "Right", "Rights", "Preferred", "Pfd", "Notes", "Debentures", "Acquisition Corp",
]
_EXCL = re.compile(r"\b(" + "|".join(re.escape(w) for w in EXCLUDE_WORDS) + r")\b", re.I)


def is_common_stock(asset: dict) -> bool:
    sym, name = asset.get("symbol", ""), asset.get("name", "") or ""
    if asset.get("exchange") not in EXCHANGES or asset.get("class", "us_equity") != "us_equity":
        return False
    if not re.fullmatch(r"[A-Z]{1,5}", sym):  # drops share classes like BRK.B and test symbols
        return False
    return not _EXCL.search(name)


@dataclass
class DailyStats:
    prior_close: float
    atr14: float
    adv20: float
    sessions: int


def daily_stats(bars: list[dict]) -> DailyStats | None:
    """bars: daily bars strictly before the test day, oldest first (Alpaca keys o h l c v t)."""
    if len(bars) < MIN_HISTORY:
        return None
    trs = []
    for prev, b in zip(bars[-15:-1], bars[-14:]):
        trs.append(max(b["h"] - b["l"], abs(b["h"] - prev["c"]), abs(b["l"] - prev["c"])))
    adv = sum(b["c"] * b["v"] for b in bars[-20:]) / 20
    return DailyStats(bars[-1]["c"], sum(trs) / len(trs), adv, len(bars))


def passes(stats: DailyStats | None) -> bool:
    return bool(stats) and stats.prior_close >= MIN_PRICE and stats.adv20 >= MIN_ADV and stats.sessions >= MIN_HISTORY


def build(assets: list[dict], daily: dict[str, list[dict]], day: str) -> dict[str, DailyStats]:
    """assets: Alpaca asset list. daily: {symbol: daily bars}. Bars on or after `day` are ignored."""
    out = {}
    for a in assets:
        if not is_common_stock(a):
            continue
        rows = [b for b in daily.get(a["symbol"], []) if b["t"][:10] < day]
        st = daily_stats(rows)
        if passes(st):
            out[a["symbol"]] = st
    return out
