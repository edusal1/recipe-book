"""Where the bot's "fair price" comes from: your own picks, or sharp bookmaker odds."""
from __future__ import annotations

import csv
import difflib
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import requests

from .polymarket import Market, parse_time

# ---------- your own probabilities (picks.csv) ----------


@dataclass
class Pick:
    match: str      # text found in the market question, e.g. "Will Arsenal win"
    prob: float     # your probability that the answer is YES (0-1)
    note: str = ""


def parse_prob(raw: str) -> float:
    s = raw.strip().rstrip("%")
    p = float(s)
    if p > 1 or raw.strip().endswith("%"):
        p /= 100
    if not 0 < p < 1:
        raise ValueError(f"probability must be between 0 and 100%: {raw!r}")
    return p


def load_picks(path: str | Path) -> list[Pick]:
    path = Path(path)
    if not path.exists():
        return []
    picks = []
    with path.open(newline="", encoding="utf-8") as f:
        rows = (line for line in f if line.strip() and not line.lstrip().startswith("#"))
        for row in csv.DictReader(rows):
            if not (row.get("match") or "").strip():
                continue
            picks.append(Pick(row["match"].strip(), parse_prob(row["my_prob"]),
                              (row.get("note") or "").strip()))
    return picks


def pick_for(market: Market, picks: list[Pick]) -> Pick | None:
    q = market.question.lower()
    hits = [p for p in picks if p.match.lower() in q]
    return hits[0] if len(hits) == 1 else None


# ---------- sharp bookmaker odds (optional) ----------

ODDS_API = "https://api.the-odds-api.com/v4"
_DROP = {"fc", "cf", "afc", "sc", "ac", "club", "de", "the", "cd", "ud", "ssc", "as", "rc", "fk", "sk"}


def norm_team(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if w not in _DROP)


def same_team(a: str, b: str) -> bool:
    a, b = norm_team(a), norm_team(b)
    if not a or not b:
        return False
    wa, wb = set(a.split()), set(b.split())
    if wa <= wb or wb <= wa:           # "Arsenal" vs "Arsenal London"
        return True
    if wa & wb and (wa - wb) and (wb - wa):
        return False                   # "Manchester United" vs "Manchester City"
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


@dataclass
class OddsEvent:
    home: str
    away: str
    start: datetime | None
    probs: dict[str, float]   # "home" / "draw" / "away", margin removed


def devig(decimal_odds: list[float]) -> list[float]:
    """Turn bookmaker odds into probabilities that add up to 100%."""
    raw = [1 / o for o in decimal_odds]
    total = sum(raw)
    return [r / total for r in raw]


def parse_odds_events(data: list[dict], bookmaker: str) -> list[OddsEvent]:
    out = []
    for ev in data:
        book = next((b for b in ev.get("bookmakers", []) if b.get("key") == bookmaker), None)
        h2h = next((m for m in (book or {}).get("markets", []) if m.get("key") == "h2h"), None)
        if not h2h:
            continue
        prices = {o["name"]: float(o["price"]) for o in h2h["outcomes"]}
        home, away = ev["home_team"], ev["away_team"]
        if not {home, away, "Draw"} <= prices.keys():
            continue
        ph, pd, pa = devig([prices[home], prices["Draw"], prices[away]])
        out.append(OddsEvent(home, away, parse_time(ev.get("commence_time")),
                             {"home": ph, "draw": pd, "away": pa}))
    return out


def fetch_odds(sports: list[str], bookmaker: str, api_key: str) -> list[OddsEvent]:
    events: list[OddsEvent] = []
    for sport in sports:
        r = requests.get(f"{ODDS_API}/sports/{sport}/odds", timeout=15, params={
            "apiKey": api_key, "regions": "eu", "markets": "h2h",
            "bookmakers": bookmaker, "oddsFormat": "decimal",
        })
        if r.status_code == 404:
            continue
        r.raise_for_status()
        events.extend(parse_odds_events(r.json(), bookmaker))
    return events


_WIN = re.compile(r"will (.+?) win", re.I)


def odds_prob_for(market: Market, events: list[OddsEvent]) -> float | None:
    """Fair YES probability for a "Will X win?" / "...end in a draw?" market."""
    teams = re.split(r"\s+vs\.?\s+", market.event_title, flags=re.I)
    if len(teams) != 2:
        return None
    for ev in events:
        if market.start_time and ev.start and abs((ev.start - market.start_time).total_seconds()) > 3 * 3600:
            continue
        straight = same_team(teams[0], ev.home) and same_team(teams[1], ev.away)
        flipped = same_team(teams[0], ev.away) and same_team(teams[1], ev.home)
        if not (straight or flipped):
            continue
        if "draw" in market.question.lower():
            return ev.probs["draw"]
        m = _WIN.search(market.question)
        if not m:
            return None
        if same_team(m.group(1), ev.home):
            return ev.probs["home"]
        if same_team(m.group(1), ev.away):
            return ev.probs["away"]
        return None
    return None
