"""Write (and optionally commit) the 9:00 thesis. Run at 09:01 ET on trading days.

    python -m ips.run_thesis --repo . [--day YYYY-MM-DD] [--commit] [--late]

Human picks: put up to 3 lines like `NVDA long: reason` in logs/human/YYYY-MM-DD.txt before
running. Re-running before 09:30 regenerates the file with the latest picks.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import premarket, thesis, universe
from .alpaca_data import Client
from .premarket import ET


def utc(day: str, hh: int, mm: int) -> str:
    dt = datetime.fromisoformat(f"{day}T{hh:02d}:{mm:02d}:00").replace(tzinfo=ET)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pm_window_sums(bars: list[dict]) -> dict[str, float]:
    """{date: pre-market dollar volume 04:00-08:44} from multi-day 15-minute bars."""
    out = {}
    for b in bars:
        t = premarket.bar_time(b)
        if premarket.START <= t.time() < premarket.CUTOFF:
            d = t.date().isoformat()
            out[d] = out.get(d, 0.0) + b.get("vw", b["c"]) * b["v"]
    return out


def load_cache(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def run(api: Client, repo: Path, day: str, cache_path: Path, now: datetime) -> Path:
    assets = api.assets()
    commons = [a["symbol"] for a in assets if universe.is_common_stock(a)]
    start = (date.fromisoformat(day) - timedelta(days=130)).isoformat()
    daily = api.bars(commons + ["SPY", "QQQ"], "1Day", start, utc(day, 0, 0))
    uni = universe.build(assets, daily, day)
    syms = sorted(uni)

    pmbars = api.bars(syms + ["SPY", "QQQ"], "15Min", utc(day, 4, 0), utc(day, 8, 44))   # Alpaca's end is inclusive: stop before the 08:45 bar
    pm = {s: premarket.features(s, pmbars.get(s, []), uni[s].prior_close, day) for s in syms}

    cache = load_cache(cache_path)
    need = [s for s in syms if len([d for d in cache.get(s, {}) if d < day]) < 20]
    if need:  # one-time backfill of 20+ prior sessions
        hist = api.bars(need, "15Min", utc((date.fromisoformat(day) - timedelta(days=35)).isoformat(), 4, 0), utc(day, 0, 0))
        for s in need:
            cache.setdefault(s, {}).update(pm_window_sums(hist.get(s, [])))
    rvol = {}
    for s in syms:
        prior = [v for d, v in sorted(cache.get(s, {}).items()) if d < day]
        rvol[s] = premarket.relative(pm[s].dollar_vol, prior)
        cache.setdefault(s, {})[day] = pm[s].dollar_vol
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache))

    market = {}
    for idx in ("SPY", "QQQ"):
        rows = [b for b in daily.get(idx, []) if b["t"][:10] < day]
        if rows:
            f = premarket.features(idx, pmbars.get(idx, []), rows[-1]["c"], day)
            market[idx] = round(f.gap_pct, 2) if f.gap_pct is not None else "n/a"

    passing = thesis.rules_arm(pm, rvol, top_n=None)
    human_file = repo / "logs" / "human" / f"{day}.txt"
    picks, problems = thesis.parse_human(human_file.read_text() if human_file.exists() else "", set(syms))
    humans = []
    for t, d, why in picks:
        p = pm[t]
        humans.append(thesis.Candidate(t, "human", d, round(p.gap_pct or 0, 2), round(p.dollar_vol),
                                       round(rvol[t], 2) if rvol[t] else None, reason=why))

    prior_rows = [b for b in daily.get("SPY", []) if b["t"][:10] < day]
    prev_close_utc = utc(prior_rows[-1]["t"][:10], 16, 0) if prior_rows else utc(day, 0, 0)
    for c in passing + humans:   # v2 needs news for every passing stock, before ranking
        try:
            items = api.news([c.ticker], prev_close_utc, utc(day, 8, 45))
        except Exception as e:
            problems.append(f"news unavailable for {c.ticker}: {e}")
            items, c.extra["news_ok"] = [], False
        c.headlines, c.top_headline = len(items), (items[0].get("headline", "") if items else "")
    cands = passing[:thesis.TOP_N] + thesis.news_arm(passing) + humans

    out = repo / "logs" / "thesis"
    out.mkdir(parents=True, exist_ok=True)
    md = thesis.render(day, len(syms), market, cands, problems, now.strftime("%H:%M:%S"))
    (out / f"{day}.md").write_text(md)
    (out / f"{day}.json").write_text(json.dumps({
        "day": day, "rules_version": "v1+v2", "generated_et": now.isoformat(), "universe": syms,
        "atr14": {s: round(uni[s].atr14, 4) for s in syms},
        "candidates": [asdict(c) for c in cands], "market": market, "problems": problems}, indent=1))
    return out / f"{day}.md"


def git_commit(repo: Path, paths: list[Path], message: str):
    subprocess.run(["git", "-C", str(repo), "add", *map(str, paths)], check=True)
    if subprocess.run(["git", "-C", str(repo), "diff", "--cached", "--quiet"]).returncode == 0:
        return  # nothing changed
    subprocess.run(["git", "-C", str(repo), "commit", "-m", message], check=True)
    subprocess.run(["git", "-C", str(repo), "push"], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--day")
    ap.add_argument("--cache", default="data/pm_history.json", help="local only; data/ is gitignored")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--late", action="store_true", help="allow running after 09:29:59 (marked LATE)")
    a = ap.parse_args(argv)
    now = datetime.now(ET)
    day = a.day or now.date().isoformat()
    if day == now.date().isoformat() and now.time() >= datetime.strptime("09:30", "%H:%M").time() and not a.late:
        raise SystemExit("It's past 09:30 ET: a thesis written now doesn't count. Use --late to write one marked LATE.")
    repo = Path(a.repo).resolve()
    api = Client()
    if not api.is_trading_day(day):
        print(f"{day}: market closed, nothing to do")
        return
    path = run(api, repo, day, repo / a.cache, now)
    if a.late:
        path.write_text("**LATE: written after 09:30, excluded from results.**\n\n" + path.read_text())
    if a.commit:
        human = repo / "logs" / "human" / f"{day}.txt"
        git_commit(repo, [path, path.with_suffix(".json")] + ([human] if human.exists() else []), f"Thesis {day}" + (" (LATE)" if a.late else ""))
    print(path)


if __name__ == "__main__":
    main()
