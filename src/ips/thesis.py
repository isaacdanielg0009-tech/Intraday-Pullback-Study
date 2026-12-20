"""RULES.md section 2: pick the rules-arm candidates and write the 9:00 thesis file."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

MIN_GAP, MIN_PM_DV, MIN_PM_RVOL, TOP_N, MAX_HUMAN = 2.0, 2e6, 2.0, 10, 3


@dataclass
class Candidate:
    ticker: str
    arm: str
    direction: str
    gap_pct: float
    pm_dollar_vol: float
    pm_rvol: float | None
    headlines: int = 0
    top_headline: str = ""
    reason: str = ""
    extra: dict = field(default_factory=dict)


def rules_arm(pm: dict, rvol: dict, top_n: int | None = TOP_N) -> list[Candidate]:
    """pm: {sym: Premarket}; rvol: {sym: float|None}. Returns at most top_n (None = all), best first."""
    out = []
    for sym, p in pm.items():
        rv = rvol.get(sym)
        if p.gap_pct is None or rv is None:
            continue
        if abs(p.gap_pct) >= MIN_GAP and p.dollar_vol >= MIN_PM_DV and rv >= MIN_PM_RVOL:
            out.append(Candidate(sym, "rules", "long" if p.gap_pct > 0 else "short", round(p.gap_pct, 2),
                                 round(p.dollar_vol), round(rv, 2)))
    out.sort(key=lambda c: (-c.pm_rvol, c.ticker))
    return out if top_n is None else out[:top_n]


def news_arm(passing: list[Candidate]) -> list[Candidate]:
    """RULES v2: v1 screens + at least one headline, filtered before ranking; top 10."""
    from dataclasses import replace
    return [replace(c, arm="rules_news") for c in passing if (c.headlines or 0) >= 1 and c.extra.get("news_ok", True)][:TOP_N]


HUMAN_LINE = re.compile(r"^\s*([A-Z]{1,5})\s+(long|short)\s*[:\-]\s*(.+)$", re.I)


def parse_human(text: str, universe: set[str]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Lines like 'NVDA long: reason'. Returns (picks, problems). Tickers outside the universe are refused."""
    picks, problems = [], []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = HUMAN_LINE.match(line)
        if not m:
            problems.append(f"could not read: {line.strip()}")
            continue
        t, d, why = m.group(1).upper(), m.group(2).lower(), m.group(3).strip()
        if t not in universe:
            problems.append(f"{t} is not in today's universe")
        elif len(picks) >= MAX_HUMAN:
            problems.append(f"{t} ignored: at most {MAX_HUMAN} human picks")
        else:
            picks.append((t, d, why))
    return picks, problems


def render(day: str, universe_n: int, market: dict, cands: list[Candidate], problems: list[str], generated: str) -> str:
    lines = [f"# Thesis {day}", "",
             f"Generated {generated} ET under RULES v1. Pre-market window 04:00–08:44 ET (15-minute bars).", "",
             f"- Universe: {universe_n} stocks",
             f"- SPY pre-market gap: {market.get('SPY', 'n/a')}%",
             f"- QQQ pre-market gap: {market.get('QQQ', 'n/a')}%", ""]
    for arm, title in (("rules", "Rules arm, v1"), ("rules_news", "News arm, v2"), ("human", "Human arm")):
        cs = [c for c in cands if c.arm == arm]
        lines += [f"## {title} ({len(cs)})", ""]
        if not cs:
            lines += ["No candidates.", ""]
            continue
        lines.append("```yaml")
        for c in cs:
            lines += [f"- ticker: {c.ticker}", f"  arm: {c.arm}", f"  direction: {c.direction}",
                      f"  gap_pct: {c.gap_pct}", f"  pm_dollar_vol: {c.pm_dollar_vol:.3g}",
                      f"  pm_rvol: {c.pm_rvol}", f"  headlines: {c.headlines}",
                      f"  top_headline: {json.dumps(c.top_headline[:160])}"]
            if c.reason:
                lines.append(f"  reason: {json.dumps(c.reason[:200])}")
        lines += ["```", ""]
    if problems:
        lines += ["## Notes", ""] + [f"- {p}" for p in problems] + [""]
    return "\n".join(lines)
