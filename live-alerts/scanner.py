"""Automatic scanner: finds today's games in your leagues, watches each one, and stops at the daily cap.

Each run uses requests from API-Football's daily allowance:
  1 request to list today's games, 1 request per check of a watched game,
  and 2 requests for each half-time and full-time stats report.
The count resets at 00:00 UTC.
"""
from __future__ import annotations

import json
import time
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

import alerts

ROOT = Path(__file__).resolve().parent
USAGE = ROOT / "usage.json"


class Budget:
    """Counts requests used today (UTC) and refuses to go over the cap."""

    def __init__(self, path: Path, cap: int, reserve: int):
        self.path, self.cap, self.reserve = path, cap, reserve
        self.today = datetime.now(timezone.utc).date().isoformat()
        self.count = 0
        if path.exists():
            data = json.loads(path.read_text())
            if data.get("date") == self.today:
                self.count = int(data.get("count", 0))

    def can_spend(self, n: int = 1) -> bool:
        if self.count + n > self.cap:
            return False
        remaining = alerts.LAST_REMAINING
        return remaining is None or remaining - n >= self.reserve

    def record(self, n: int = 1) -> None:
        self.count += n
        self.path.write_text(json.dumps({"date": self.today, "count": self.count}))


def todays_games(leagues: list[dict], budget: Budget) -> list[dict]:
    ids = {lg["id"]: lg["name"] for lg in leagues}
    fixtures = alerts.api("/fixtures", {"date": budget.today})
    budget.record()
    return [f for f in fixtures if f["league"]["id"] in ids]


def in_window(f: dict, now: datetime, before: int, after: int) -> bool:
    kick = datetime.fromisoformat(f["fixture"]["date"])
    return kick - timedelta(minutes=before) <= now <= kick + timedelta(minutes=after)


def run(cfg: dict) -> None:
    sc = cfg["scanner"]
    budget = Budget(USAGE, sc["daily_cap"], sc["reserve"])
    if not budget.can_spend(1):
        print(f"Daily cap reached ({budget.count}/{sc['daily_cap']}). Nothing to do until 00:00 UTC.")
        return
    games = todays_games(sc["leagues"], budget)
    if not games:
        print("No games in your leagues today.")
        return
    print(f"Today's games ({len(games)}):")
    for f in games:
        kick = datetime.fromisoformat(f["fixture"]["date"]).astimezone()
        print(f"  {f['league']['name']}: {f['teams']['home']['name']} vs {f['teams']['away']['name']}"
              f" at {kick:%H:%M} local")
    alerts.send(f"Today's games: {len(games)}. Watching {len(games)} match(es) in your leagues.",
                title="Scanner")

    watching = [{"f": f, "seen": None, "ht": False, "ft": False, "limit_told": False}
                for f in games]
    while watching:
        now = datetime.now(timezone.utc)
        for w in list(watching):
            f = w["f"]
            name = f"{f['teams']['home']['name']} vs {f['teams']['away']['name']}"
            if not in_window(f, now, sc["window_before"], sc["window_after"]):
                if now > datetime.fromisoformat(f["fixture"]["date"]) + timedelta(minutes=sc["window_after"]):
                    watching.remove(w)  # too late to watch
                continue
            if not budget.can_spend(1):
                if not w["limit_told"]:
                    alerts.send(f"Daily request limit reached. Stopped watching {name}.", title="Limit")
                    w["limit_told"] = True
                continue
            try:
                found = alerts.api("/fixtures", {"id": f["fixture"]["id"]})
            except requests.RequestException as e:
                print(f"Network problem, will retry: {e}")
                continue
            budget.record()
            if not found:
                continue
            f = w["f"] = found[0]
            status = f["fixture"]["status"]["short"]
            events = f.get("events") or []
            score = alerts.score_line(f)
            if w["seen"] is None:
                w["seen"] = {alerts.event_key(e) for e in events}
                alerts.send(f"Watching {name}\nNow: {score}", title="Match update")
            else:
                for e in events:
                    k = alerts.event_key(e)
                    if k not in w["seen"]:
                        w["seen"].add(k)
                        msg = alerts.describe_event(e, score)
                        if msg:
                            alerts.send(msg, title=name)
            if status == "HT" and not w["ht"] and budget.can_spend(2):
                w["ht"] = True
                stats = alerts.api("/fixtures/statistics", {"fixture": f["fixture"]["id"]})
                budget.record(2)
                alerts.send(f"HALF TIME\n{score}\n\n" + alerts.stats_report(stats, name), title=name)
            if status == "FT":
                if not w["ft"] and budget.can_spend(2):
                    w["ft"] = True
                    stats = alerts.api("/fixtures/statistics", {"fixture": f["fixture"]["id"]})
                    budget.record(2)
                    alerts.send(f"FULL TIME\n{score}\n\n" + alerts.stats_report(stats, name), title=name)
                watching.remove(w)
        if watching:
            time.sleep(sc["poll_seconds"])
    print(f"Done for today. Requests used: {budget.count}/{sc['daily_cap']}")


if __name__ == "__main__":
    alerts.load_env(ROOT / ".env")
    with (ROOT / "config.toml").open("rb") as f:
        run(tomllib.load(f))
