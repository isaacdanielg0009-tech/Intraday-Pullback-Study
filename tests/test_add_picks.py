import importlib.util
from datetime import datetime
from pathlib import Path

from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location("add_picks", Path(__file__).resolve().parents[1] / "scripts/mac/add_picks.py")
ap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ap)
ET = ZoneInfo("America/New_York")


def test_target_day():
    assert ap.target_day(datetime(2026, 12, 28, 8, 0, tzinfo=ET)) == "2026-12-28"     # Monday morning
    assert ap.target_day(datetime(2026, 12, 28, 9, 30, tzinfo=ET)) == "2026-12-29"    # after the open
    assert ap.target_day(datetime(2027, 1, 1, 20, 0, tzinfo=ET)) == "2027-01-04"      # Friday night -> Monday
    assert ap.target_day(datetime(2027, 1, 2, 12, 0, tzinfo=ET)) == "2027-01-04"      # Saturday
    assert ap.target_day(datetime(2026, 12, 31, 10, 0, tzinfo=ET)) == "2027-01-04"    # skips New Year


def test_applescript_quoting():
    assert ap.applescript('say "hi" \\ ok') == '"say \\"hi\\" \\\\ ok"'
