import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import alerts  # noqa: E402

FIX = {
    "fixture": {"id": 9, "status": {"short": "2H", "elapsed": 58}},
    "teams": {"home": {"name": "Athletic Club"}, "away": {"name": "Real Betis"}},
    "goals": {"home": 1, "away": 0},
}


def goal(minute, player="Iñaki Williams", team="Athletic Club", detail="Normal Goal", extra=None):
    return {"time": {"elapsed": minute, "extra": extra}, "type": "Goal", "detail": detail,
            "team": {"name": team}, "player": {"name": player}}


def card(minute, detail="Yellow Card", team="Real Betis"):
    return {"time": {"elapsed": minute, "extra": None}, "type": "Card", "detail": detail,
            "team": {"name": team}, "player": {"name": "Someone"}}


def test_score_line():
    assert alerts.score_line(FIX) == "Athletic Club 1 - 0 Real Betis (58')"


def test_goal_and_red_card_messages():
    msg = alerts.describe_event(goal(58), alerts.score_line(FIX))
    assert msg.startswith("GOAL 58' Athletic Club: Iñaki Williams")
    assert "RED CARD" in alerts.describe_event(card(70, "Red Card"), "x")
    assert "RED CARD" in alerts.describe_event(card(70, "Second Yellow card"), "x")
    assert alerts.describe_event(card(20), "x").startswith("Yellow card 20'")


def test_stoppage_time_and_noise_skipped():
    assert alerts.describe_event(goal(90, extra=3), "x").startswith("GOAL 90'+3 ")
    sub = {"time": {"elapsed": 60, "extra": None}, "type": "subst", "detail": "Substitution 1",
           "team": {"name": "x"}, "player": {"name": "y"}}
    assert alerts.describe_event(sub, "x") is None
    assert alerts.describe_event(goal(30, detail="Missed Penalty"), "x") is None


def test_event_key_dedupes():
    assert alerts.event_key(goal(58)) == alerts.event_key(goal(58))
    assert alerts.event_key(goal(58)) != alerts.event_key(goal(59))


def test_find_fixture_by_team_names():
    fixtures = [{"teams": {"home": {"name": "Chelsea"}, "away": {"name": "Aston Villa"}}, "id": 1},
                {"teams": {"home": {"name": "Athletic Club"}, "away": {"name": "Real Betis"}}, "id": 2}]
    assert alerts.find_fixture(fixtures, "athletic club", "real betis")["id"] == 2
    assert alerts.find_fixture(fixtures, "Arsenal", "Chelsea") is None


def test_stats_report():
    stats = [
        {"team": {"name": "Athletic Club"}, "statistics": [
            {"type": "Ball Possession", "value": "56%"}, {"type": "Total Shots", "value": 9},
            {"type": "Shots on Goal", "value": 4}, {"type": "Fouls", "value": None}]},
        {"team": {"name": "Real Betis"}, "statistics": [
            {"type": "Ball Possession", "value": "44%"}, {"type": "Total Shots", "value": 3},
            {"type": "Shots on Goal", "value": 1}, {"type": "Fouls", "value": 7}]},
    ]
    text = alerts.stats_report(stats, "Athletic Club vs Real Betis")
    assert "Ball Possession: 56% - 44%" in text
    assert "Total Shots: 9 - 3" in text
    assert "Fouls: n/a - 7" in text
    assert alerts.stats_report([], "T").endswith("No statistics yet.")


def test_weather_text_and_failure(monkeypatch):
    class R:
        def raise_for_status(self):
            pass

        def json(self):
            return {"current": {"temperature_2m": 9.5, "weather_code": 61, "wind_speed_10m": 14.2,
                                "precipitation": 0.4}}
    monkeypatch.setattr(alerts.requests, "get", lambda *a, **k: R())
    assert alerts.weather(43.26, -2.95) == "light rain, 9.5°C, wind 14.2 km/h"

    def boom(*a, **k):
        raise alerts.requests.ConnectionError("down")
    monkeypatch.setattr(alerts.requests, "get", boom)
    assert alerts.weather(43.26, -2.95) == "unavailable"
