import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import prematch  # noqa: E402


def row(name, hp, hgf, hga, ap, agf, aga):
    return {"team": {"name": name},
            "home": {"played": hp, "goals": {"for": hgf, "against": hga}},
            "away": {"played": ap, "goals": {"for": agf, "against": aga}}}


TABLE = [
    row("Strong", 10, 25, 5, 10, 22, 8),
    row("Average", 10, 15, 14, 10, 13, 15),
    row("Weak", 10, 8, 25, 10, 6, 28),
]


def test_probabilities_sum_to_one():
    p = prematch.outcome_probs(1.6, 1.1)
    assert abs(p["Home win"] + p["Draw"] + p["Away win"] - 1) < 1e-9
    assert abs(p["Over 2.5"] + p["Under 2.5"] - 1) < 1e-9


def test_strong_home_side_is_favoured():
    rates = prematch.league_rates(TABLE)
    lh, la = prematch.expected_goals(TABLE[0], TABLE[2], rates)
    probs = prematch.outcome_probs(lh, la)
    assert lh > la
    assert probs["Home win"] > probs["Away win"]


def test_pick_is_most_likely_outcome():
    probs = {"Home win": 0.5, "Draw": 0.3, "Away win": 0.2, "Over 2.5": 0.4, "Under 2.5": 0.6}
    assert prematch.pick_for(probs) == ("Home win", 0.5)
    assert prematch.pick_for(probs, prematch.GOAL_MARKETS) == ("Under 2.5", 0.6)


def test_league_averages():
    rates = prematch.league_rates(TABLE)
    assert round(rates["home_avg"], 2) == round((25 + 15 + 8) / 30, 2)
    assert round(rates["away_avg"], 2) == round((22 + 13 + 6) / 30, 2)
