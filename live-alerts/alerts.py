"""Live match alerts: goals, cards, kick-off weather, half-time and full-time reports sent to your phone.

Data: API-Football (live scores, events, statistics). Weather: Open-Meteo (no key needed).
This sends facts only. It does not give betting advice and places no bets.
"""
from __future__ import annotations

import argparse
import os
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
API = "https://v3.football.api-sports.io"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 15
REPORT_KEYS = ["Ball Possession", "Total Shots", "Shots on Goal", "Corner Kicks", "Fouls", "Yellow Cards", "Red Cards"]
WMO = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "fog", 48: "fog",
       51: "drizzle", 53: "drizzle", 55: "drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
       71: "snow", 73: "snow", 75: "heavy snow", 80: "showers", 81: "showers", 82: "heavy showers",
       95: "thunderstorm", 96: "thunderstorm", 99: "thunderstorm"}


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def send(text: str, title: str = "Live match") -> None:
    print(text)
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("(NTFY_TOPIC is not set, so this was not sent to your phone.)")
        return
    try:
        requests.post(f"https://ntfy.sh/{topic}", data=text.encode("utf-8"),
                      headers={"Title": title}, timeout=TIMEOUT).raise_for_status()
    except requests.RequestException as e:
        print(f"(ntfy failed: {e})")


LAST_REMAINING: int | None = None  # requests left today, as reported by API-Football


def api(path: str, params: dict) -> list:
    global LAST_REMAINING
    key = os.environ.get("FOOTBALL_API_KEY")
    if not key:
        raise SystemExit("FOOTBALL_API_KEY is missing from live-alerts/.env")
    r = requests.get(f"{API}{path}", params=params, headers={"x-apisports-key": key}, timeout=TIMEOUT)
    r.raise_for_status()
    remaining = r.headers.get("x-ratelimit-requests-remaining")
    LAST_REMAINING = int(remaining) if remaining and remaining.isdigit() else LAST_REMAINING
    body = r.json()
    if body.get("errors"):
        raise RuntimeError(f"API-Football error: {body['errors']}")
    return body.get("response", [])


def find_fixture(fixtures: list, home_kw: str, away_kw: str) -> dict | None:
    for f in fixtures:
        h = f["teams"]["home"]["name"].lower()
        a = f["teams"]["away"]["name"].lower()
        if home_kw.lower() in h and away_kw.lower() in a:
            return f
    return None


def score_line(f: dict) -> str:
    t, g, st = f["teams"], f["goals"], f["fixture"]["status"]
    minute = st.get("elapsed")
    clock = f" ({minute}')" if minute is not None else ""
    return f"{t['home']['name']} {g['home'] or 0} - {g['away'] or 0} {t['away']['name']}{clock}"


def event_key(ev: dict) -> tuple:
    return (ev["time"]["elapsed"], ev["time"].get("extra"), ev["type"], ev["detail"],
            ev["team"]["name"], ev["player"].get("name"))


def describe_event(ev: dict, score: str) -> str | None:
    if ev["type"] == "Goal" and ev["detail"] != "Missed Penalty":
        kind = "GOAL"
    elif ev["type"] == "Card":
        kind = "RED CARD" if ("Red" in ev["detail"] or "Second Yellow" in ev["detail"]) else "Yellow card"
    else:
        return None  # substitutions and the like are noise for this purpose
    t, extra = ev["time"]["elapsed"], ev["time"].get("extra")
    minute = f"{t}'" + (f"+{extra}" if extra else "")
    player = ev["player"].get("name") or "unknown player"
    return f"{kind} {minute} {ev['team']['name']}: {player}\n{score}"


def stats_report(stats: list, title: str) -> str:
    if not stats:
        return f"{title}\nNo statistics yet."
    teams = [s["team"]["name"] for s in stats]
    vals = {s["team"]["name"]: {x["type"]: x["value"] for x in s["statistics"]} for s in stats}
    lines = [title]
    for k in REPORT_KEYS:
        row = [str(vals[t].get(k)) if vals[t].get(k) is not None else "n/a" for t in teams]
        lines.append(f"{k}: " + " - ".join(row))
    return "\n".join(lines)


def weather(lat: float, lon: float) -> str:
    try:
        r = requests.get(WEATHER_API, timeout=TIMEOUT, params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,precipitation,weather_code,wind_speed_10m"})
        r.raise_for_status()
        c = r.json()["current"]
        sky = WMO.get(c["weather_code"], "unknown")
        return f"{sky}, {c['temperature_2m']}°C, wind {c['wind_speed_10m']} km/h"
    except (requests.RequestException, KeyError, ValueError):
        return "unavailable"


def run(cfg: dict) -> None:
    poll = int(cfg.get("poll_seconds", 120))
    today = datetime.now(timezone.utc).date().isoformat()
    fixtures = api("/fixtures", {"date": today})
    watching = []
    for m in cfg["matches"]:
        f = find_fixture(fixtures, m["home"], m["away"])
        if f is None:
            print(f"No fixture found today for {m['home']} vs {m['away']}. Check the team names in config.toml.")
            continue
        watching.append({"id": f["fixture"]["id"], "cfg": m, "seen": None, "ht": False, "ft": False,
                         "wx": weather(m["lat"], m["lon"])})
    if not watching:
        print("Nothing to watch today.")
        return
    print(f"Watching {len(watching)} match(es). Checking every {poll} seconds. Ctrl+C to stop.")

    while watching:
        for w in list(watching):
            name = f"{w['cfg']['home']} vs {w['cfg']['away']}"
            try:
                found = api("/fixtures", {"id": w["id"]})
            except requests.RequestException as e:
                print(f"Network problem, will retry: {e}")
                continue
            if not found:
                continue
            f = found[0]
            status = f["fixture"]["status"]["short"]
            if status == "NS":
                continue  # not kicked off yet

            events = f.get("events") or []
            if w["seen"] is None:  # first look: don't replay goals that already happened
                w["seen"] = {event_key(e) for e in events}
                send(f"Watching {name} at {w['cfg']['venue']}\nNow: {score_line(f)}\nWeather: {w['wx']}",
                     title="Match update")
            else:
                for e in events:
                    k = event_key(e)
                    if k in w["seen"]:
                        continue
                    w["seen"].add(k)
                    msg = describe_event(e, score_line(f))
                    if msg:
                        send(msg, title=name)

            if status == "HT" and not w["ht"]:
                w["ht"] = True
                stats = api("/fixtures/statistics", {"fixture": w["id"]})
                send(f"HALF TIME\n{score_line(f)}\n\n" + stats_report(stats, name), title=name)

            if status == "FT":
                if not w["ft"]:
                    w["ft"] = True
                    stats = api("/fixtures/statistics", {"fixture": w["id"]})
                    send(f"FULL TIME\n{score_line(f)}\n\n" + stats_report(stats, name), title=name)
                watching.remove(w)
        if watching:
            time.sleep(poll)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Live match alerts to your phone")
    p.add_argument("--test", action="store_true", help="send one test message to your phone and exit")
    args = p.parse_args(argv)
    load_env(ROOT / ".env")
    if args.test:
        send("Live alerts test. If you can read this, your phone is set up.", title="Test")
        return
    with (ROOT / "config.toml").open("rb") as f:
        cfg = tomllib.load(f)
    try:
        run(cfg)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
