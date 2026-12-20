"""RULES.md section 9 metrics, on per-trade results (fixed $10,000 unit, no compounding)."""
from __future__ import annotations

import random
from statistics import mean


def summary(trades: list[dict], seed=11, resamples=10_000) -> dict:
    n = len(trades)
    if n == 0:
        return {"trades": 0}
    net = [t["net_pct"] for t in trades]
    wins, losses = [x for x in net if x > 0], [x for x in net if x <= 0]
    gross = [t["gross_pct"] for t in trades]
    net2x = [g - 2 * (g - x) for g, x in zip(gross, net)]
    cum = peak = dd = 0.0
    for t in sorted(trades, key=lambda t: (t["day"], t.get("entry_m", 0))):
        cum += t["net_usd"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    lo, hi = bootstrap_ci(net, seed, resamples)
    clo, chi = cluster_ci(trades, seed, resamples)
    return {
        "trades": n,
        "win_rate_pct": round(100 * len(wins) / n, 1),
        "avg_win_pct": round(mean(wins), 3) if wins else None,
        "avg_loss_pct": round(mean(losses), 3) if losses else None,
        "expectancy_pct": round(mean(net), 4),
        "expectancy_ci95_pct": [round(lo, 4), round(hi, 4)],
        "expectancy_ci95_by_day_pct": [round(clo, 4), round(chi, 4)],
        "expectancy_2x_costs_pct": round(mean(net2x), 4),
        "total_net_usd": round(sum(t["net_usd"] for t in trades), 2),
        "max_drawdown_usd": round(dd, 2),
        "exits": {r: sum(1 for t in trades if t["reason"] == r) for r in ("target", "stop", "time")},
    }


def bootstrap_ci(xs, seed=11, resamples=10_000, alpha=0.05):
    rng = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(rng.choice(xs) for _ in range(n)) / n for _ in range(resamples))
    return ms[int(alpha / 2 * resamples)], ms[int((1 - alpha / 2) * resamples) - 1]


def daily_returns(trades: list[dict], days: list[str]) -> list[float]:
    """One % return per trading day: the day's trades share one capital unit equally; 0 on no-trade days."""
    by = {}
    for t in trades:
        by.setdefault(t["day"], []).append(t["net_pct"])
    return [sum(by[d]) / len(by[d]) if d in by else 0.0 for d in days]


def risk_adjusted(daily_pct: list[float], periods=252) -> dict:
    """Annualized Sharpe and Sortino (risk-free rate 0), and max drawdown of the compounded daily series."""
    n = len(daily_pct)
    if n < 2:
        return {}
    r = [x / 100 for x in daily_pct]
    m = sum(r) / n
    sd = (sum((x - m) ** 2 for x in r) / (n - 1)) ** 0.5
    down = (sum(min(x, 0) ** 2 for x in r) / n) ** 0.5
    eq = peak = 1.0
    dd = 0.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    return {"sharpe": round(m / sd * periods ** 0.5, 2) if sd else None,
            "sortino": round(m / down * periods ** 0.5, 2) if down else None,
            "total_return_pct": round((eq - 1) * 100, 2), "max_drawdown_pct": round(dd * 100, 2), "days": n}


def cluster_ci(trades, seed=11, resamples=10_000, alpha=0.05):
    """Bootstrap that resamples whole days, since trades on the same day share market moves."""
    by = {}
    for t in trades:
        by.setdefault(t["day"], []).append(t["net_pct"])
    days = list(by)
    rng = random.Random(seed)
    ms = []
    for _ in range(resamples):
        xs = [x for d in (rng.choice(days) for _ in days) for x in by[d]]
        ms.append(sum(xs) / len(xs))
    ms.sort()
    return ms[int(alpha / 2 * resamples)], ms[int((1 - alpha / 2) * resamples) - 1]


def p_value(strategy_mean: float, random_means: list[float]) -> float | None:
    if not random_means:
        return None
    return round(sum(1 for m in random_means if m >= strategy_mean) / len(random_means), 4)


def breakdown(trades: list[dict], key) -> dict:
    groups = {}
    for t in trades:
        groups.setdefault(key(t), []).append(t)
    return {k: {"trades": len(v), "win_rate_pct": round(100 * sum(t["net_pct"] > 0 for t in v) / len(v), 1),
                "expectancy_pct": round(mean(t["net_pct"] for t in v), 4)} for k, v in sorted(groups.items())}


def gap_bucket(t):
    g = abs(t.get("gap_pct") or 0)
    return "2-4%" if g < 4 else ("4-8%" if g < 8 else ">8%")


def time_bucket(t):
    m = t["signal_m"]
    return "10:00-10:14" if m < 45 else ("10:15-10:29" if m < 60 else "10:30-10:44")


def standard_breakdowns(trades):
    return {
        "news": breakdown(trades, lambda t: "news" if (t.get("headlines") or 0) > 0 else "no news"),
        "gap_size": breakdown(trades, gap_bucket),
        "direction": breakdown(trades, lambda t: t["direction"]),
        "signal_time": breakdown(trades, time_bucket),
    }
