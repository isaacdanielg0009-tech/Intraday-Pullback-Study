"""Forward test, 10:00-12:00: watch the thesis candidates, log signals and exits, commit as it goes.

    python -m ips.run_signals --repo . [--day YYYY-MM-DD] [--commit] [--replay]

Start it at about 10:14 ET; it runs until every trade has exited (about 12:20 ET at the latest).
With the free data plan, bars arrive 15 minutes late, so each signal is logged roughly 16-17
minutes after its bar, still before any exit is possible (the time exit is at 12:00).

--replay runs a past day all at once from historical bars, with no commits and no options
overlay. Use it to check the pipeline; replay results are not part of the study.
"""
from __future__ import annotations

import argparse
import csv
import json
import time as _time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import options, signals
from .alpaca_data import Client
from .premarket import ET, bar_time
from .run_thesis import git_commit, utc

SIG_COLS = ["logged_et", "ticker", "arm", "direction", "signal_bar_et", "vwap", "atr14", "pm_rvol", "gap_pct",
            "headlines", "rule"]
TRADE_COLS = ["logged_et", "ticker", "arm", "direction", "entry_et", "raw_entry", "entry", "target", "stop",
              "exit_et", "raw_exit", "exit", "reason", "gross_pct", "net_pct", "net_usd",
              "opt_contract", "opt_qty", "opt_entry_ask", "opt_entry_quote_time", "opt_exit_bid",
              "opt_exit_quote_time", "opt_net_usd", "opt_net_pct", "opt_skip"]
DELAY = timedelta(minutes=16)   # free plan: SIP bars are available 15 minutes after they close


def to_bars(rows: list[dict], day: str) -> dict[int, signals.Bar]:
    out = {}
    for r in rows:
        t = bar_time(r)
        if t.date().isoformat() != day:
            continue
        m = signals.minute_of(t)
        if 0 <= m < 390:
            out[m] = signals.Bar(m, r["o"], r["h"], r["l"], r["c"], r["v"], r.get("vw", r["c"]))
    return out


def hhmm(day: str, m: int) -> str:
    return f"{day} {9 + (30 + m) // 60:02d}:{(30 + m) % 60:02d}"


def profiles(api, syms, day) -> dict:
    start = utc((date.fromisoformat(day) - timedelta(days=35)).isoformat(), 9, 30)
    hist = api.bars(syms, "1Min", start, utc(day, 0, 0))
    out = {}
    for s in syms:
        by_day = {}
        for r in hist.get(s, []):
            t = bar_time(r)
            d = t.date().isoformat()
            m = signals.minute_of(t)
            if d < day and 0 <= m < 390:
                by_day.setdefault(d, {})[m] = signals.Bar(m, r["o"], r["h"], r["l"], r["c"], r["v"], r.get("vw", r["c"]))
        out[s] = signals.cum_profile([by_day[d] for d in sorted(by_day)])
    return out


class Day:
    def __init__(self, api, repo: Path, day: str, clock, commit=False, replay=False, sleep=_time.sleep):
        self.api, self.repo, self.day, self.clock, self.commit, self.replay, self.sleep = api, repo, day, clock, commit, replay, sleep
        th = json.loads((repo / "logs" / "thesis" / f"{day}.json").read_text())
        self.late = (repo / "logs" / "thesis" / f"{day}.md").read_text().startswith("**LATE")
        self.atr = th["atr14"]
        self.cands = th["candidates"]
        self.sig_path = repo / "logs" / "signals" / f"{day}.csv"
        self.trade_path = repo / "logs" / "trades" / f"{day}.csv"
        self.state = {}          # ticker -> dict(scan status, trade, opt)
        self.taken = {}

    def _append(self, path, cols, row):
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        with path.open("a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in cols})

    def _commit(self, msg):
        if self.commit and not self.replay:
            git_commit(self.repo, [p for p in (self.sig_path, self.trade_path) if p.exists()], msg)

    def step(self, now: datetime) -> bool:
        """One pass. Returns True when the day is finished."""
        avail_end = now - DELAY
        upto = signals.minute_of(avail_end.astimezone(ET)) - 1 if not self.replay else 389
        syms = sorted({c["ticker"] for c in self.cands})
        rows = self.api.bars(syms, "1Min", utc(self.day, 9, 30),
                             avail_end.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if not self.replay else utc(self.day, 16, 0))
        bars = {s: to_bars(rows.get(s, []), self.day) for s in syms}
        logged = now.astimezone(ET).strftime("%H:%M:%S")

        new_sigs = []
        for c in self.cands:
            key = (c["ticker"], c["arm"])
            st = self.state.setdefault(key, {"status": "waiting"})
            if st["status"] != "waiting":
                continue
            d = 1 if c["direction"] == "long" else -1
            sc = signals.scan(bars[c["ticker"]], d, self.atr[c["ticker"]], self.prof.get(c["ticker"]), upto)
            st["status"] = sc.status
            if sc.status == "signal":
                new_sigs.append((sc.signal_m, -(c.get("pm_rvol") or 0), c, sc, d))
        new_sigs.sort(key=lambda x: (x[0], x[1]))
        for m, _, c, sc, d in new_sigs:
            st = self.state[(c["ticker"], c["arm"])]
            if self.taken.get(c["arm"], 0) >= signals.MAX_PER_ARM:
                st["status"] = "over_daily_limit"
                continue
            self.taken[c["arm"]] = self.taken.get(c["arm"], 0) + 1
            st.update(signal_m=m, d=d, c=c)
            self._append(self.sig_path, SIG_COLS, {
                "logged_et": logged, "ticker": c["ticker"], "arm": c["arm"], "direction": c["direction"],
                "signal_bar_et": hhmm(self.day, m), "vwap": round(sc.vwap, 4), "atr14": self.atr[c["ticker"]],
                "pm_rvol": c.get("pm_rvol"), "gap_pct": c.get("gap_pct"), "headlines": c.get("headlines"),
                "rule": ("v2-news" if c["arm"] == "rules_news" else "v1-pullback") + ("-LATE" if self.late else "")})
        if new_sigs:
            self._commit(f"Signals {self.day} {logged}")

        exits = False
        for key, st in self.state.items():
            if "signal_m" not in st or st.get("done"):
                continue
            b = bars[key[0]]
            if "trade" not in st:
                nb = signals.next_bar(b, st["signal_m"], upto)
                if nb is None:
                    continue
                st["trade"] = signals.open_trade(nb, st["d"], self.atr[key[0]])
                st["opt"] = self._opt_open(key[0], st["d"], st["trade"].raw_entry)
            t = signals.manage(st["trade"], b, st["d"], upto)
            if t.exit is None:
                continue
            st["done"] = exits = True
            row = {"logged_et": logged, "ticker": key[0], "arm": key[1], "direction": st["c"]["direction"],
                   "entry_et": hhmm(self.day, t.entry_m), "raw_entry": t.raw_entry, "entry": round(t.entry, 4),
                   "target": round(t.target, 4), "stop": round(t.stop, 4), "exit_et": hhmm(self.day, t.exit_m),
                   "raw_exit": t.raw_exit, "exit": round(t.exit, 4), "reason": t.reason, **signals.result(t, st["d"])}
            row.update(self._opt_close(st.get("opt")))
            self._append(self.trade_path, TRADE_COLS, row)
        if exits:
            self._commit(f"Exits {self.day} {logged}")

        window_over = upto >= signals.LAST
        open_left = any("signal_m" in st and not st.get("done") for st in self.state.values())
        return window_over and not open_left and all(st["status"] != "waiting" for st in self.state.values())

    def _opt_open(self, sym, d, px):
        if self.replay:
            return {"skip": "replay: no options"}
        try:
            nxt = (date.fromisoformat(self.day) + timedelta(days=1)).isoformat()
            chain = self.api.option_chain(sym, "C" if d > 0 else "P", px * 0.99, px * 1.01, nxt)
            occ, info = options.choose(chain, d, px, self.day)
            return info
        except Exception as e:
            return {"skip": f"error: {e}"}

    def _opt_close(self, info):
        if not info or info.get("skip"):
            return {"opt_contract": (info or {}).get("contract", ""), "opt_skip": (info or {}).get("skip", "")}
        try:
            q = self.api.option_quote(info["contract"])
            r = options.close(info, q)
        except Exception as e:
            return {"opt_contract": info["contract"], "opt_skip": f"exit quote error: {e}"}
        return {"opt_contract": info["contract"], "opt_qty": info["qty"], "opt_entry_ask": info["ask"],
                "opt_entry_quote_time": info["quote_time"], "opt_exit_bid": r["exit_bid"],
                "opt_exit_quote_time": r["exit_quote_time"], "opt_net_usd": r["net_usd"], "opt_net_pct": r["net_pct"]}

    def run(self, poll=30, stop_at=(12, 25)):
        self.prof = profiles(self.api, sorted({c["ticker"] for c in self.cands}), self.day)
        while True:
            now = self.clock()
            if self.step(now):
                break
            if self.replay:
                break
            if (now.astimezone(ET).hour, now.astimezone(ET).minute) >= stop_at:
                break
            self.sleep(poll)
        self._finish()

    def _finish(self):
        """Write a one-line status per candidate so 'no trade' days are recorded too."""
        out = self.repo / "logs" / "signals" / f"{self.day}_status.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({f"{t}|{a}": st["status"] if "signal_m" not in st else ("exited" if st.get("done") else "open")
                                   for (t, a), st in sorted(self.state.items())}, indent=1))
        if self.commit and not self.replay:
            git_commit(self.repo, [out] + [p for p in (self.sig_path, self.trade_path) if p.exists()], f"Day end {self.day}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--day")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--replay", action="store_true")
    a = ap.parse_args(argv)
    day = a.day or datetime.now(ET).date().isoformat()
    api = Client()
    if not a.replay and not api.is_trading_day(day):
        print(f"{day}: market closed, nothing to do")
        return
    repo = Path(a.repo).resolve()
    if a.replay:  # keep replay output out of the real logs
        import shutil, tempfile
        tmp = Path(tempfile.mkdtemp())
        (tmp / "logs" / "thesis").mkdir(parents=True)
        for ext in (".json", ".md"):
            shutil.copy(repo / "logs" / "thesis" / f"{day}{ext}", tmp / "logs" / "thesis" / f"{day}{ext}")
        repo = tmp
    Day(api, repo, day, lambda: datetime.now(timezone.utc), commit=a.commit, replay=a.replay).run()
    print("done:", repo / "logs")


if __name__ == "__main__":
    main()
