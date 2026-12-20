import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

spec = importlib.util.spec_from_file_location("h6", Path(__file__).resolve().parents[1] / "research/h6_golden_cross.py")
h6 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h6)


def test_golden_cross_detects_one_signal(tmp_path, monkeypatch):
    d0 = date(2022, 1, 3)
    days = [d0 + timedelta(days=k) for k in range(1200)]
    days = [d.isoformat() for d in days if d.weekday() < 5][:700]
    # falls for 300 sessions, then rises: the 50-day crosses the 200-day once
    px = [100 - 0.1 * k for k in range(300)] + [70 + 0.3 * k for k in range(400)]
    rows = [[d, p, p * 1.01, p * 0.99, p, 1e6] for d, p in zip(days, px)]
    monkeypatch.setattr(h6, "load_or_fetch", lambda: {"XYZ": rows})
    monkeypatch.setattr(h6, "REPO", tmp_path)
    (tmp_path / "results").mkdir()
    h6.main()
    res = json.loads((tmp_path / "results" / "h6_golden_cross.json").read_text())
    assert res["signals"] == 1 and res["c_20_sessions"]["mean_pct"] > 0
