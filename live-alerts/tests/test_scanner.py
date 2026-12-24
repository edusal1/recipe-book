import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import alerts  # noqa: E402
import scanner  # noqa: E402

LEAGUES = [{"name": "Premier League", "id": 39}, {"name": "La Liga", "id": 140}]


def test_budget_caps_and_counts(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "LAST_REMAINING", None)
    b = scanner.Budget(tmp_path / "u.json", cap=3, reserve=0)
    assert b.can_spend(3) and not b.can_spend(4)
    b.record(2)
    assert b.count == 2 and not b.can_spend(2) and b.can_spend(1)


def test_budget_stops_at_api_reserve(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "LAST_REMAINING", 4)
    b = scanner.Budget(tmp_path / "u.json", cap=95, reserve=5)
    assert not b.can_spend(1)


def test_budget_resets_on_new_utc_day(tmp_path, monkeypatch):
    p = tmp_path / "u.json"
    p.write_text('{"date": "2000-01-01", "count": 90}')
    assert scanner.Budget(p, cap=95, reserve=0).count == 0


def test_only_selected_leagues(tmp_path, monkeypatch):
    fixtures = [
        {"league": {"id": 39, "name": "Premier League"}, "teams": {}, "fixture": {}},
        {"league": {"id": 999, "name": "Philippines Cup"}, "teams": {}, "fixture": {}},
    ]
    monkeypatch.setattr(alerts, "api", lambda path, params: fixtures)
    monkeypatch.setattr(alerts, "LAST_REMAINING", None)
    b = scanner.Budget(tmp_path / "u.json", cap=95, reserve=5)
    games = scanner.todays_games(LEAGUES, b)
    assert [g["league"]["id"] for g in games] == [39]
    assert b.count == 1


def test_window():
    now = datetime(2026, 12, 26, 15, 0, tzinfo=timezone.utc)
    kick = (now + timedelta(minutes=5)).isoformat()
    f = {"fixture": {"date": kick}}
    assert scanner.in_window(f, now, before=10, after=150)
    late = {"fixture": {"date": (now - timedelta(minutes=200)).isoformat()}}
    assert not scanner.in_window(late, now, before=10, after=150)
