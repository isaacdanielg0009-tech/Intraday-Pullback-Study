"""RULES.md section 10: options overlay (secondary). Never changes which signals are taken.

Contract choice and the liquidity check follow the idea of Quant-Me Model 1.3.1's options
context: read the chain's quotes and refuse contracts whose spreads are too wide to trade.
"""
from __future__ import annotations

import math
from datetime import date

BUDGET, FEE, MAX_SPREAD, MIN_BID, STRIKE_BAND = 700.0, 0.65, 0.10, 0.10, 0.01


def parse_occ(sym: str):
    """'NVDA261231C00190000' -> ('NVDA', date(2026,12,31), 'C', 190.0)"""
    root, rest = sym[:-15], sym[-15:]
    return root, date(2000 + int(rest[:2]), int(rest[2:4]), int(rest[4:6])), rest[6], int(rest[7:]) / 1000


def choose(snapshots: dict, direction: int, price: float, day: str) -> tuple[str | None, dict]:
    """snapshots: {occ: snapshot}. Returns (contract, info) or (None, {'skip': reason})."""
    want = "C" if direction > 0 else "P"
    rows = []
    for occ, s in snapshots.items():
        try:
            _, exp, cp, k = parse_occ(occ)
        except Exception:
            continue
        if cp != want or exp.isoformat() <= day or abs(k / price - 1) > STRIKE_BAND:
            continue
        rows.append((exp, abs(k - price), k, occ, s))
    if not rows:
        return None, {"skip": "no contract"}
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    exp, _, k, occ, s = rows[0]
    q = s.get("latestQuote") or {}
    bid, ask = q.get("bp") or 0.0, q.get("ap") or 0.0
    info = {"contract": occ, "expiry": exp.isoformat(), "strike": k, "bid": bid, "ask": ask, "quote_time": q.get("t")}
    mid = (bid + ask) / 2
    if bid < MIN_BID or ask <= 0 or mid <= 0 or (ask - bid) / mid > MAX_SPREAD:
        return None, {**info, "skip": "illiquid"}
    qty = math.floor(BUDGET / (ask * 100))
    if qty < 1:
        return None, {**info, "skip": "too expensive"}
    return occ, {**info, "qty": qty, "cost": round(qty * ask * 100 + qty * FEE, 2)}


def close(entry: dict, quote: dict) -> dict:
    bid = quote.get("bp") or 0.0
    proceeds = entry["qty"] * bid * 100 - entry["qty"] * FEE
    net = proceeds - entry["cost"]
    return {"exit_bid": bid, "exit_quote_time": quote.get("t"), "net_usd": round(net, 2),
            "net_pct": round(net / entry["cost"] * 100, 2)}
