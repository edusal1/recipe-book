"""Read-only access to Polymarket's public market data (no account needed)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

import requests

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
TIMEOUT = 15


@dataclass
class Outcome:
    name: str        # "Yes" / "No"
    token_id: str


@dataclass
class Market:
    slug: str
    question: str
    event_title: str
    start_time: datetime | None
    outcomes: list[Outcome] = field(default_factory=list)
    min_size: float = 5.0      # minimum order size in shares
    tick: float = 0.01         # price increment
    neg_risk: bool = False
    accepting_orders: bool = True

    def outcome(self, name: str) -> Outcome | None:
        for o in self.outcomes:
            if o.name.lower() == name.lower():
                return o
        return None


@dataclass
class Book:
    best_bid: float | None
    best_ask: float | None
    ask_size: float          # shares available at the best ask


def parse_time(value) -> datetime | None:
    """Gamma returns a mix of ISO formats ("...Z", "2026-12-22 20:00:00+00")."""
    if not value:
        return None
    s = str(value).strip().replace("Z", "+00:00").replace(" ", "T", 1)
    if len(s) >= 3 and s[-3] in "+-" and s[-2:].isdigit():  # "+00" -> "+00:00"
        s += ":00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _json_list(value) -> list:
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return []
    return []


def parse_event(event: dict) -> list[Market]:
    markets = []
    for m in event.get("markets") or []:
        if m.get("closed") or m.get("active") is False:
            continue
        names = _json_list(m.get("outcomes"))
        tokens = _json_list(m.get("clobTokenIds"))
        if not names or len(names) != len(tokens):
            continue
        start = (parse_time(m.get("gameStartTime"))
                 or parse_time(event.get("startTime"))
                 or parse_time(event.get("startDate")))
        markets.append(Market(
            slug=m.get("slug", ""),
            question=m.get("question", ""),
            event_title=event.get("title", ""),
            start_time=start,
            outcomes=[Outcome(n, str(t)) for n, t in zip(names, tokens)],
            min_size=float(m.get("orderMinSize") or 5),
            tick=float(m.get("orderPriceMinTickSize") or 0.01),
            neg_risk=bool(m.get("negRisk")),
            accepting_orders=m.get("acceptingOrders", True) is not False,
        ))
    return markets


def fetch_markets(tag_slug: str, hours_ahead: float, now: datetime | None = None) -> list[Market]:
    """Open markets in a category whose match starts within `hours_ahead`."""
    now = now or datetime.now(timezone.utc)
    out: list[Market] = []
    offset = 0
    while offset < 1000:
        r = requests.get(f"{GAMMA}/events", timeout=TIMEOUT, params={
            "tag_slug": tag_slug, "active": "true", "closed": "false",
            "limit": 100, "offset": offset,
        })
        r.raise_for_status()
        events = r.json()
        if not events:
            break
        for ev in events:
            out.extend(parse_event(ev))
        offset += len(events)
        if len(events) < 100:
            break
    return [m for m in out
            if m.start_time and 0 < (m.start_time - now).total_seconds() <= hours_ahead * 3600]


def parse_book(data: dict) -> Book:
    bids = [(float(b["price"]), float(b["size"])) for b in data.get("bids", [])]
    asks = [(float(a["price"]), float(a["size"])) for a in data.get("asks", [])]
    best_bid = max(bids)[0] if bids else None
    if not asks:
        return Book(best_bid, None, 0.0)
    best_ask = min(p for p, _ in asks)
    size = sum(s for p, s in asks if p == best_ask)
    return Book(best_bid, best_ask, size)


def fetch_book(token_id: str) -> Book:
    r = requests.get(f"{CLOB}/book", params={"token_id": token_id}, timeout=TIMEOUT)
    r.raise_for_status()
    return parse_book(r.json())


def resolution(slug: str) -> dict[str, float] | None:
    """Final payout per outcome name ({"Yes": 1.0, "No": 0.0}) once a market has resolved."""
    r = requests.get(f"{GAMMA}/markets", params={"slug": slug}, timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    if not data:
        return None
    return parse_resolution(data[0])


def parse_resolution(m: dict) -> dict[str, float] | None:
    if not m.get("closed"):
        return None
    names = _json_list(m.get("outcomes"))
    prices = [float(p) for p in _json_list(m.get("outcomePrices"))]
    if len(names) != len(prices) or not any(p >= 0.99 for p in prices):
        return None  # closed but not settled yet
    return dict(zip(names, prices))
