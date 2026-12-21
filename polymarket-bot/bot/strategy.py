"""Decide whether a price is worth buying, and how much."""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Settings:
    kelly_fraction: float = 0.25
    max_stake_pct: float = 0.25
    min_stake: float = 1.0
    min_edge: float = 0.05
    min_price: float = 0.10
    max_price: float = 0.90
    fee_rate: float = 0.0


@dataclass
class Bet:
    outcome: str      # "Yes" or "No"
    fair: float       # our probability for this outcome
    price: float      # price we pay per share
    edge: float       # fair - price after fees
    shares: float
    cost: float

    @property
    def payout_if_win(self) -> float:
        return self.shares  # each winning share pays $1


def kelly(fair: float, price: float) -> float:
    """Share of the bankroll the Kelly formula says to bet on a $1-payout share at `price`."""
    if price <= 0 or price >= 1:
        return 0.0
    return max(0.0, (fair - price) / (1 - price))


def size_bet(outcome: str, fair: float, price: float, available: float,
             bankroll: float, min_shares: float, s: Settings) -> Bet | None:
    """Return a bet, or None if this price is not worth it or can't be sized sensibly."""
    if not (s.min_price <= price <= s.max_price):
        return None
    eff_price = price * (1 + s.fee_rate)
    edge = fair - eff_price
    if edge < s.min_edge:
        return None

    cap = bankroll * s.max_stake_pct
    stake = min(bankroll * s.kelly_fraction * kelly(fair, eff_price), cap)
    stake = max(stake, s.min_stake)            # Polymarket's $1 minimum
    shares = math.floor(stake / eff_price * 100) / 100
    shares = max(shares, min_shares)           # the market's minimum order size
    shares = min(shares, math.floor(available * 100) / 100)
    cost = round(shares * eff_price, 4)

    if shares < min_shares or cost < s.min_stake or cost > cap + 1e-9 or cost > bankroll:
        return None  # too small to place, or bigger than we're willing to risk
    return Bet(outcome, round(fair, 4), price, round(edge, 4), shares, cost)


def best_bet(fair_yes: float, yes_ask: float | None, yes_size: float,
             no_ask: float | None, no_size: float,
             bankroll: float, min_shares: float, s: Settings) -> Bet | None:
    """Check both sides (buy YES if it's cheap, buy NO if YES is overpriced); keep the bigger edge."""
    options = []
    if yes_ask is not None:
        options.append(size_bet("Yes", fair_yes, yes_ask, yes_size, bankroll, min_shares, s))
    if no_ask is not None:
        options.append(size_bet("No", 1 - fair_yes, no_ask, no_size, bankroll, min_shares, s))
    options = [o for o in options if o]
    return max(options, key=lambda b: b.edge) if options else None
