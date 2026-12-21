import importlib.util
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ever_big_keep_filter():
    v3 = load("v3", "research/v3_download.py")
    small = [["d", 10, 10, 10, 10, 1e5]] * 40
    big = [["d", 50, 50, 50, 50, 1e6]] * 40
    assert not v3.ever_big(small) and v3.ever_big(big)


def test_h9_window_beats_other_days_when_returns_are_put_there():
    h9 = load("h9", "research/h9_test.py")
    days = [date(2015, 12, 1) + timedelta(days=k) for k in range(700)]
    days = [d.isoformat() for d in days if d.weekday() < 5]
    win = set()
    for i in range(len(days) - 1):
        if days[i][:7] != days[i + 1][:7]:
            win.update({i, i + 1, i + 2, i + 3})
    px, rows = 100.0, []
    for i, d in enumerate(days):
        px *= 1.003 if i in win else 0.9995
        rows.append([d, px, px, px, px, 1])
    h9.END = days[-1]
    res = h9.run(rows)
    assert res["difference_pct"] > 0.3 and res["difference_ci95_by_month"][0] > 0
    assert res["window_days"] > 0 and res["months"] > 10
