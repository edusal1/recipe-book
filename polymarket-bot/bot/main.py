"""Command line: python -m bot scan | run | loop | status | settle"""
from __future__ import annotations

import argparse
import os
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import fair, polymarket
from .ledger import Ledger
from .notify import notify
from .strategy import Settings, best_bet
from .trader import LiveTrader, PaperTrader

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config() -> dict:
    with (ROOT / "config.toml").open("rb") as f:
        return tomllib.load(f)


def settings_from(cfg: dict) -> Settings:
    b, s = cfg["bankroll"], cfg["strategy"]
    return Settings(kelly_fraction=b["kelly_fraction"], max_stake_pct=b["max_stake_pct"],
                    min_stake=b["min_stake"], min_edge=s["min_edge"], min_price=s["min_price"],
                    max_price=s["max_price"], fee_rate=s.get("fee_rate", 0.0))


def find_bets(cfg: dict, ledger: Ledger):
    """Yield (market, fair_yes, source, bet) for every market where we have a fair price."""
    picks = fair.load_picks(ROOT / "picks.csv")
    odds_events = []
    if cfg["odds"]["enabled"]:
        key = os.environ.get("ODDS_API_KEY")
        if not key:
            print("Odds comparison is on but ODDS_API_KEY is missing from .env; using picks.csv only.")
        else:
            odds_events = fair.fetch_odds(cfg["odds"]["sports"], cfg["odds"]["bookmaker"], key)

    now = datetime.now(timezone.utc)
    min_lead = cfg["strategy"]["min_minutes_to_kickoff"] * 60
    markets = polymarket.fetch_markets(cfg["markets"]["tag_slug"], cfg["markets"]["hours_ahead"], now)
    print(f"Scanning {len(markets)} open soccer markets; {len(picks)} picks; {len(odds_events)} bookmaker matches.")
    s = settings_from(cfg)

    for m in markets:
        if not m.accepting_orders or (m.start_time - now).total_seconds() < min_lead:
            continue
        pick = fair.pick_for(m, picks)
        if pick:
            fair_yes, source = pick.prob, "your pick"
        else:
            fair_yes, source = fair.odds_prob_for(m, odds_events), cfg["odds"]["bookmaker"]
        if fair_yes is None:
            continue
        yes, no = m.outcome("Yes"), m.outcome("No")
        if not yes or not no:
            continue
        yb, nb = polymarket.fetch_book(yes.token_id), polymarket.fetch_book(no.token_id)
        bet = best_bet(fair_yes, yb.best_ask, yb.ask_size, nb.best_ask, nb.ask_size,
                       ledger.cash, m.min_size, s)
        yield m, fair_yes, source, (yb, nb), bet


def describe(m, fair_yes, source, books, bet) -> str:
    yb, nb = books
    kick = m.start_time.astimezone().strftime("%a %d %b %H:%M")
    head = (f"{m.question}  [{kick}]\n"
            f"   fair YES {fair_yes:.0%} ({source}) | market YES ask {yb.best_ask or '-'} | NO ask {nb.best_ask or '-'}")
    if not bet:
        return head + "\n   no bet: edge too small or can't size it"
    return (head + f"\n   BET: buy {bet.outcome} @ {bet.price:.2f} x {bet.shares:g} shares = ${bet.cost:.2f}"
            f"  (edge {bet.edge:+.0%}, pays ${bet.payout_if_win:.2f} if right)")


def cmd_scan(cfg, ledger):
    found = False
    for row in find_bets(cfg, ledger):
        found = True
        print(describe(*row))
    if not found:
        print("No markets matched your picks or the bookmaker odds. Add lines to picks.csv.")


def settle_all(ledger: Ledger) -> None:
    for pos in list(ledger.open):
        payouts = polymarket.resolution(pos["slug"])
        if payouts:
            done = ledger.settle(pos["slug"], payouts)
            result = "WON" if done["profit"] > 0 else "LOST"
            notify(f"{result} {done['profit']:+.2f}: {done['question']} -> bankroll ${ledger.cash:.2f}")


def cmd_run(cfg, ledger):
    settle_all(ledger)
    mode = cfg["trading"]["mode"]
    trader = LiveTrader(cfg["trading"]["signature_type"]) if mode == "live" else PaperTrader()
    max_open = cfg["bankroll"]["max_open_positions"]
    for m, fair_yes, source, books, bet in find_bets(cfg, ledger):
        if not bet or ledger.has_position(m.slug):
            continue
        if len(ledger.open) >= max_open:
            print(f"Already {max_open} bets open; not placing more.")
            break
        outcome = m.outcome(bet.outcome)
        try:
            order_id = trader.buy(outcome.token_id, bet.price, bet.shares, m.tick, m.neg_risk)
        except Exception as e:  # keep going; one failed order shouldn't stop the bot
            notify(f"Order failed for {m.question}: {e}")
            continue
        ledger.record_buy(m.slug, m.question, bet.outcome, outcome.token_id,
                          bet.shares, bet.price, bet.cost, trader.mode, order_id)
        notify(f"[{trader.mode.upper()}] Bought {bet.outcome} @ {bet.price:.2f} x {bet.shares:g} = ${bet.cost:.2f}"
               f" | fair {fair_yes if bet.outcome == 'Yes' else 1 - fair_yes:.0%} ({source})\n{m.question}"
               f"\nCash left: ${ledger.cash:.2f}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="bot", description="Polymarket soccer value bot")
    p.add_argument("command", choices=["scan", "run", "loop", "status", "settle"])
    p.add_argument("--every", type=int, default=10, help="minutes between runs for 'loop'")
    args = p.parse_args(argv)

    load_env(ROOT / ".env")
    cfg = load_config()
    ledger = Ledger(ROOT / "state.json", cfg["bankroll"]["starting"])
    print(f"Mode: {cfg['trading']['mode'].upper()}")

    if args.command == "status":
        print(ledger.summary())
    elif args.command == "settle":
        settle_all(ledger)
        print(ledger.summary())
    elif args.command == "scan":
        cmd_scan(cfg, ledger)
    elif args.command == "run":
        cmd_run(cfg, ledger)
    else:
        while True:
            try:
                cfg = load_config()  # pick up edits to config.toml without restarting
                cmd_run(cfg, ledger)
            except requests.RequestException as e:
                print(f"Network problem, will retry: {e}")
            print(f"Sleeping {args.every} min... (Ctrl+C to stop)")
            time.sleep(args.every * 60)


if __name__ == "__main__":
    main()
