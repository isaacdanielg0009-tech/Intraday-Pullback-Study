"""Minimal read-only Alpaca client for market data and the asset list.

Keys come from the environment (APCA_API_KEY_ID / APCA_API_SECRET_KEY, or ALPACA_API_KEY /
ALPACA_SECRET_KEY). They are never written to disk or to the repository. This client cannot
place orders.
"""
from __future__ import annotations

import os
import time

DATA_URL = "https://data.alpaca.markets"
ASSETS_URL = "https://paper-api.alpaca.markets/v2/assets"
CALENDAR_URL = "https://paper-api.alpaca.markets/v2/calendar"


def _keys():
    k = os.environ.get("APCA_API_KEY_ID") or os.environ.get("ALPACA_API_KEY")
    s = os.environ.get("APCA_API_SECRET_KEY") or os.environ.get("ALPACA_SECRET_KEY")
    if not k or not s:
        raise SystemExit("Alpaca keys not set in the environment")
    return k, s


class Client:
    def __init__(self, session=None, min_gap=0.32, sleep=time.sleep):
        if session is None:
            import requests
            k, s = _keys()
            session = requests.Session()
            session.headers.update({"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
        self.session, self.min_gap, self.sleep, self._last = session, min_gap, sleep, 0.0

    def get(self, url, params=None, retries=3):
        for attempt in range(retries + 1):
            wait = self.min_gap - (time.monotonic() - self._last)
            if wait > 0:
                self.sleep(wait)
            self._last = time.monotonic()
            r = self.session.get(url, params=params, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                if attempt < retries:
                    self.sleep(2 ** attempt)
                    continue
            r.raise_for_status()
            return r.json()

    def assets(self, status="active"):
        return self.get(ASSETS_URL, {"status": status, "asset_class": "us_equity"})

    def bars(self, symbols, timeframe, start, end, feed="sip", chunk=200, adjustment="split"):
        """Multi-symbol bars, all pages. Returns {symbol: [bar, ...]} in time order."""
        out = {}
        symbols = list(symbols)
        for i in range(0, len(symbols), chunk):
            params = {"symbols": ",".join(symbols[i:i + chunk]), "timeframe": timeframe, "start": start,
                      "end": end, "feed": feed, "adjustment": adjustment, "limit": 10000}
            while True:
                j = self.get(f"{DATA_URL}/v2/stocks/bars", params)
                for sym, rows in (j.get("bars") or {}).items():
                    out.setdefault(sym, []).extend(rows)
                tok = j.get("next_page_token")
                if not tok:
                    break
                params = {**params, "page_token": tok}
        return out

    def news(self, symbols, start, end, limit=50):
        """Headlines for the given symbols, all pages, newest first."""
        out = []
        params = {"symbols": ",".join(symbols), "start": start, "end": end, "limit": limit}
        while True:
            j = self.get(f"{DATA_URL}/v1beta1/news", params)
            out.extend(j.get("news") or [])
            tok = j.get("next_page_token")
            if not tok:
                return out
            params = {**params, "page_token": tok}

    def is_trading_day(self, day):
        rows = self.get(CALENDAR_URL, {"start": day, "end": day})
        return any(r.get("date") == day for r in rows or [])

    def option_chain(self, underlying, cp, lo, hi, exp_after, feed="indicative"):
        """Snapshots for one underlying, strikes lo..hi, expiries after exp_after (exclusive). All pages."""
        out = {}
        params = {"feed": feed, "type": "call" if cp == "C" else "put", "strike_price_gte": round(lo, 2),
                  "strike_price_lte": round(hi, 2), "expiration_date_gte": exp_after, "limit": 1000}
        while True:
            j = self.get(f"{DATA_URL}/v1beta1/options/snapshots/{underlying}", params)
            out.update(j.get("snapshots") or {})
            tok = j.get("next_page_token")
            if not tok:
                return out
            params = {**params, "page_token": tok}

    def option_quote(self, contract, feed="indicative"):
        j = self.get(f"{DATA_URL}/v1beta1/options/snapshots", {"symbols": contract, "feed": feed})
        return ((j.get("snapshots") or {}).get(contract) or {}).get("latestQuote") or {}

    def cash_dividends(self, symbols, start, end):
        """{symbol: [ex_date, ...]} from Alpaca's corporate-actions history, all pages."""
        out = {}
        params = {"symbols": ",".join(symbols), "types": "cash_dividend", "start": start, "end": end, "limit": 1000}
        while True:
            j = self.get(f"{DATA_URL}/v1/corporate-actions", params)
            for d in ((j.get("corporate_actions") or {}).get("cash_dividends") or []):
                if d.get("ex_date"):
                    out.setdefault(d["symbol"], []).append(d["ex_date"])
            tok = j.get("next_page_token")
            if not tok:
                return out
            params = {**params, "page_token": tok}
