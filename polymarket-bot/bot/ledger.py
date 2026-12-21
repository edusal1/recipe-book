"""Keeps track of the bankroll, open bets and results in state.json."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class Ledger:
    def __init__(self, path: str | Path, starting: float):
        self.path = Path(path)
        if self.path.exists():
            self.data = json.loads(self.path.read_text())
        else:
            self.data = {"starting": starting, "cash": starting, "open": [], "closed": []}

    @property
    def cash(self) -> float:
        return self.data["cash"]

    @property
    def open(self) -> list[dict]:
        return self.data["open"]

    def has_position(self, slug: str) -> bool:
        return any(p["slug"] == slug for p in self.open)

    def record_buy(self, slug: str, question: str, outcome: str, token_id: str,
                   shares: float, price: float, cost: float, mode: str, order_id: str = "") -> dict:
        pos = {
            "slug": slug, "question": question, "outcome": outcome, "token_id": token_id,
            "shares": shares, "price": price, "cost": cost, "mode": mode, "order_id": order_id,
            "opened_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self.data["cash"] = round(self.cash - cost, 4)
        self.open.append(pos)
        self.save()
        return pos

    def settle(self, slug: str, payouts: dict[str, float]) -> dict | None:
        pos = next((p for p in self.open if p["slug"] == slug), None)
        if not pos:
            return None
        paid = round(pos["shares"] * payouts.get(pos["outcome"], 0.0), 4)
        pos.update(payout=paid, profit=round(paid - pos["cost"], 4),
                   closed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self.data["cash"] = round(self.cash + paid, 4)
        self.open.remove(pos)
        self.data["closed"].append(pos)
        self.save()
        return pos

    def summary(self) -> str:
        closed = self.data["closed"]
        wins = sum(1 for p in closed if p["profit"] > 0)
        at_risk = sum(p["cost"] for p in self.open)
        profit = sum(p["profit"] for p in closed)
        lines = [
            f"Cash: ${self.cash:.2f}   In open bets: ${at_risk:.2f}   Started with: ${self.data['starting']:.2f}",
            f"Settled bets: {len(closed)} ({wins} won)   Profit so far: ${profit:+.2f}",
        ]
        for p in self.open:
            lines.append(f"  OPEN  {p['outcome']:>3} @ {p['price']:.2f} x {p['shares']:g} = ${p['cost']:.2f}  {p['question']}")
        for p in closed[-5:]:
            lines.append(f"  DONE  {p['outcome']:>3} @ {p['price']:.2f}  {p['profit']:+.2f}  {p['question']}")
        return "\n".join(lines)

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, indent=2))
