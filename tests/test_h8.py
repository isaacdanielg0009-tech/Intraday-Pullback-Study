import importlib.util
import random
from pathlib import Path

spec = importlib.util.spec_from_file_location("h8", Path(__file__).resolve().parents[1] / "research/h8_race.py")
h8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h8)


def test_race_and_filters():
    t = lambda p, c=None: {"t": "x", "p": p, "c": c}
    assert h8.race([t(100), t(100.02), t(100.05)], +1) == "win"
    assert h8.race([t(100), t(99.97), t(99.95)], +1) == "loss"
    assert h8.race([t(100), t(99.95)], -1) == "win"
    assert h8.race([t(100), t(100.10, ["I"]), t(99.94)], +1) == "loss"     # odd lot ignored
    assert h8.race([t(100), t(100.03)], +1) == "unresolved"
    assert h8.race([], 1) == "no_data"


def test_wilson():
    lo, hi = h8.wilson(70, 100)
    assert 57 < lo < 60 and 79 < hi < 81


def test_events():
    bars = {m: (100 + 0.01 * m, 100.05 + 0.01 * m, 99.95 + 0.01 * m, 100 + 0.01 * m + 0.005, 1000) for m in range(390)}
    bars[100] = (103.0, 104.5, 102.9, 104.4, 5000)       # momentum candle
    prev = {m: (100, 101.0, 99.0, 100, 1) for m in range(390)}
    ev = h8.events("2026-01-05", bars, prev, random.Random(1))
    kinds = {e["type"] for e in ev}
    assert "E2" in kinds and "E3" in kinds and sum(e["type"] == "E0" for e in ev) == 10
    assert all(len([e for e in ev if e["type"] == k]) <= 10 for k in kinds)
    e3 = [e for e in ev if e["type"] == "E3"]
    assert e3[0]["dir"] == -1                                 # first touch of the prior high predicts a rejection
