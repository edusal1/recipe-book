"""Pre-match paper picks. Built from this season's home and away goals in each league table.

Method (simple and transparent, not a bookmaker model):
  expected goals for each side = how much that side scores and concedes at home or away,
  compared with the league average. Poisson probabilities then give chances for
  home win, draw, away win, over 2.5 and under 2.5.
Picks are logged as paper picks only (paper-log/picks_log.csv). No money is involved.
"""
from __future__ import annotations

import math
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "paper-log"))  # reuse the paper log
sys.path.insert(0, str(ROOT))

import alerts  # noqa: E402
import log  # noqa: E402
import scanner  # noqa: E402

MAX_GOALS = 10


def poisson(lam: float, k: int) -> float:
    return math.exp(-lam) * lam ** k / math.factorial(k)


def outcome_probs(lh: float, la: float) -> dict[str, float]:
    home = draw = away = over = 0.0
    for i in range(MAX_GOALS + 1):
        for j in range(MAX_GOALS + 1):
            p = poisson(lh, i) * poisson(la, j)
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
            if i + j > 2:
                over += p
    total = home + draw + away
    return {"Home win": home / total, "Draw": draw / total, "Away win": away / total,
            "Over 2.5": over / total, "Under 2.5": 1 - over / total}


def league_rates(rows: list[dict]) -> dict:
    """League averages: goals scored at home, and goals scored away, per game."""
    hg = sum(r["home"]["goals"]["for"] for r in rows)
    hp = sum(r["home"]["played"] for r in rows)
    ag = sum(r["away"]["goals"]["for"] for r in rows)
    ap = sum(r["away"]["played"] for r in rows)
    return {"home_avg": hg / hp if hp else 1.3, "away_avg": ag / ap if ap else 1.1}


def expected_goals(home: dict, away: dict, rates: dict) -> tuple[float, float]:
    """home and away are standings rows; returns expected goals for each side."""
    def rate(total_goals, played, avg):
        return (total_goals / played) / avg if played and avg else 1.0

    h_att = rate(home["home"]["goals"]["for"], home["home"]["played"], rates["home_avg"])
    h_def = rate(home["home"]["goals"]["against"], home["home"]["played"], rates["away_avg"])
    a_att = rate(away["away"]["goals"]["for"], away["away"]["played"], rates["away_avg"])
    a_def = rate(away["away"]["goals"]["against"], away["away"]["played"], rates["home_avg"])
    return h_att * a_def * rates["home_avg"], a_att * h_def * rates["away_avg"]


def standings_rows(league_id: int, season: int) -> list[dict]:
    data = alerts.api("/standings", {"league": league_id, "season": season})
    if not data:
        return []
    return data[0]["league"]["standings"][0]


RESULT_MARKETS = ("Home win", "Draw", "Away win")
GOAL_MARKETS = ("Over 2.5", "Under 2.5")


def pick_for(probs: dict[str, float], markets: tuple = RESULT_MARKETS) -> tuple[str, float]:
    """The most likely outcome among the given markets."""
    market = max(markets, key=lambda m: probs[m])
    return market, probs[market]


def run(cfg: dict, day: str) -> None:
    sc = cfg["scanner"]
    pm = cfg.get("prematch", {"season": 2026})
    budget = scanner.Budget(ROOT / "usage.json", sc["daily_cap"], sc["reserve"])
    if not budget.can_spend(1):
        print("Daily request limit reached. No picks today.")
        return
    fixtures = alerts.api("/fixtures", {"date": day})
    budget.record()
    ids = {lg["id"]: lg["name"] for lg in sc["leagues"]}
    games = [f for f in fixtures if f["league"]["id"] in ids]
    if not games:
        print(f"No games in your leagues on {day}.")
        return

    tables: dict[int, list[dict]] = {}
    for lid in {g["league"]["id"] for g in games}:
        if not budget.can_spend(1):
            print("Daily request limit reached while loading tables.")
            break
        tables[lid] = standings_rows(lid, pm["season"])
        budget.record()

    path = ROOT.parent / "paper-log" / "picks_log.csv"
    print(f"Pre-match paper picks for {day} (model only, no bookmaker odds):")
    for g in games:
        rows = tables.get(g["league"]["id"]) or []
        home_name, away_name = g["teams"]["home"]["name"], g["teams"]["away"]["name"]
        by_name = {r["team"]["name"]: r for r in rows}
        if home_name not in by_name or away_name not in by_name:
            print(f"  {home_name} vs {away_name}: team not found in table, skipped")
            continue
        rates = league_rates(rows)
        lh, la = expected_goals(by_name[home_name], by_name[away_name], rates)
        probs = outcome_probs(lh, la)
        kick = g["fixture"]["date"]
        print(f"  {g['league']['name']}: {home_name} vs {away_name} at {kick}")
        print(f"    expected goals {lh:.2f} - {la:.2f}; " +
              ", ".join(f"{k} {v:.0%}" for k, v in probs.items()))
        for markets in (RESULT_MARKETS, GOAL_MARKETS):
            market, p = pick_for(probs, markets)
            print(f"    model pick: {market} ({p:.0%})")
            log.add_pick(path, date=day, league=g["league"]["name"], home=home_name, away=away_name,
                         kickoff_utc=kick, market=market, my_prob=f"{p:.0%}",
                         note="model v1: season goals home/away, Poisson")
    print(f"Logged to {path}. Requests used today: {budget.count}/{sc['daily_cap']}")


def main() -> None:
    alerts.load_env(ROOT / ".env")
    with (ROOT / "config.toml").open("rb") as f:
        cfg = tomllib.load(f)
    day = sys.argv[1] if len(sys.argv) > 1 else (
        datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
    run(cfg, day)


if __name__ == "__main__":
    main()
