from datetime import datetime, timedelta, timezone

import pytest

from bot import fair, polymarket
from bot.ledger import Ledger
from bot.strategy import Settings, best_bet, kelly, size_bet

NOW = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)

EVENT = {
    "title": "Arsenal FC vs. Chelsea FC",
    "startDate": "2026-12-15T10:00:00Z",
    "markets": [
        {"slug": "ars-win", "question": "Will Arsenal FC win on 2026-12-22?",
         "outcomes": '["Yes", "No"]', "clobTokenIds": '["111", "222"]',
         "gameStartTime": "2026-12-22 20:00:00+00", "orderMinSize": 5,
         "orderPriceMinTickSize": 0.01, "negRisk": True, "active": True, "closed": False},
        {"slug": "draw", "question": "Will Arsenal FC vs. Chelsea FC end in a draw?",
         "outcomes": '["Yes", "No"]', "clobTokenIds": '["333", "444"]',
         "gameStartTime": "2026-12-22 20:00:00+00", "active": True, "closed": False},
        {"slug": "old", "question": "closed one", "outcomes": '["Yes","No"]',
         "clobTokenIds": '["5","6"]', "closed": True},
    ],
}


def test_parse_event_and_times():
    ms = polymarket.parse_event(EVENT)
    assert [m.slug for m in ms] == ["ars-win", "draw"]
    m = ms[0]
    assert m.start_time == datetime(2026, 12, 22, 20, tzinfo=timezone.utc)
    assert m.outcome("yes").token_id == "111" and m.neg_risk and m.min_size == 5


def test_parse_book_picks_best_prices():
    b = polymarket.parse_book({
        "bids": [{"price": "0.40", "size": "10"}, {"price": "0.45", "size": "3"}],
        "asks": [{"price": "0.52", "size": "4"}, {"price": "0.48", "size": "7"}, {"price": "0.48", "size": "2"}],
    })
    assert (b.best_bid, b.best_ask, b.ask_size) == (0.45, 0.48, 9)
    assert polymarket.parse_book({"bids": [], "asks": []}).best_ask is None


def test_resolution():
    assert polymarket.parse_resolution({"closed": False}) is None
    assert polymarket.parse_resolution({"closed": True, "outcomes": '["Yes","No"]',
                                        "outcomePrices": '["0.5","0.5"]'}) is None
    assert polymarket.parse_resolution({"closed": True, "outcomes": '["Yes","No"]',
                                        "outcomePrices": '["0","1"]'}) == {"Yes": 0.0, "No": 1.0}


def test_kelly():
    assert kelly(0.55, 0.45) == pytest.approx(0.1818, abs=1e-4)
    assert kelly(0.40, 0.45) == 0


S = Settings()


def test_no_bet_without_edge():
    assert size_bet("Yes", 0.52, 0.50, 100, 10, 5, S) is None


def test_ten_dollar_bet_respects_minimums_and_cap():
    bet = size_bet("Yes", 0.60, 0.45, 100, 10, 5, S)
    # Kelly says ~0.7% of $10 -> raised to the $1 minimum, but 5-share minimum = $2.25
    assert bet.shares == 5 and bet.cost == pytest.approx(2.25)
    assert bet.cost <= 10 * S.max_stake_pct


def test_skip_when_minimum_order_exceeds_cap():
    # 5 shares at 0.80 = $4 > 25% of $10
    assert size_bet("Yes", 0.95, 0.80, 100, 10, 5, S) is None


def test_skip_extreme_prices_and_thin_books():
    assert size_bet("Yes", 0.20, 0.05, 100, 10, 5, S) is None
    assert size_bet("Yes", 0.60, 0.45, 3, 10, 5, S) is None   # only 3 shares on offer


def test_fees_reduce_edge():
    s = Settings(fee_rate=0.10)
    assert size_bet("Yes", 0.54, 0.45, 100, 10, 5, s) is None   # 0.45*1.1=0.495 -> edge 4.5%


def test_best_bet_buys_no_when_yes_overpriced():
    bet = best_bet(0.35, yes_ask=0.48, yes_size=50, no_ask=0.53, no_size=50,
                   bankroll=20, min_shares=5, s=S)
    assert bet.outcome == "No" and bet.edge == pytest.approx(0.12)


def test_bigger_bankroll_bets_more():
    small = size_bet("Yes", 0.65, 0.45, 1000, 10, 5, S)
    big = size_bet("Yes", 0.65, 0.45, 1000, 100, 5, S)
    assert big.cost > small.cost


def test_picks(tmp_path):
    f = tmp_path / "picks.csv"
    f.write_text("# comment\nmatch,my_prob,note\nWill Arsenal FC win,55%,home form\nend in a draw,0.27,\n")
    picks = fair.load_picks(f)
    assert [p.prob for p in picks] == [0.55, 0.27]
    ms = polymarket.parse_event(EVENT)
    assert fair.pick_for(ms[0], picks).prob == 0.55
    assert fair.pick_for(ms[1], picks).prob == 0.27
    with pytest.raises(ValueError):
        fair.parse_prob("150")


def test_devig_and_odds_matching():
    probs = fair.devig([2.0, 3.5, 4.0])
    assert sum(probs) == pytest.approx(1)
    data = [{"home_team": "Arsenal", "away_team": "Chelsea", "commence_time": "2026-12-22T20:00:00Z",
             "bookmakers": [{"key": "pinnacle", "markets": [{"key": "h2h", "outcomes": [
                 {"name": "Arsenal", "price": 2.0}, {"name": "Chelsea", "price": 4.0},
                 {"name": "Draw", "price": 3.5}]}]}]}]
    events = fair.parse_odds_events(data, "pinnacle")
    ms = polymarket.parse_event(EVENT)
    assert fair.odds_prob_for(ms[0], events) == pytest.approx(probs[0])
    assert fair.odds_prob_for(ms[1], events) == pytest.approx(probs[1])
    assert fair.same_team("Atlético Madrid", "Atletico Madrid")
    assert not fair.same_team("Manchester United", "Manchester City")
    assert fair.same_team("Wolverhampton Wanderers", "Wolverhampton Wanderers FC")
    assert fair.same_team("Bayern Munchen", "Bayern München")


def test_ten_dollars_cannot_buy_favourites():
    # 5 shares at 0.53 = $2.65, more than 25% of $10, so it's skipped
    assert best_bet(0.35, 0.48, 50, 0.53, 50, bankroll=10, min_shares=5, s=S) is None


def test_ledger_round_trip(tmp_path):
    led = Ledger(tmp_path / "s.json", 10)
    led.record_buy("ars-win", "Will Arsenal win?", "Yes", "111", 5, 0.45, 2.25, "paper")
    assert led.cash == pytest.approx(7.75) and led.has_position("ars-win")
    led = Ledger(tmp_path / "s.json", 10)  # reload from disk
    done = led.settle("ars-win", {"Yes": 1.0, "No": 0.0})
    assert done["profit"] == pytest.approx(2.75) and led.cash == pytest.approx(12.75)
    assert "Profit so far: $+2.75" in led.summary()


def test_ntfy_sends_to_topic():
    from bot import notify
    calls = []

    def fake_post(url, **kw):
        calls.append((url, kw))
        return type("R", (), {"raise_for_status": lambda self: None})()

    assert notify.send_ntfy("hi", env={"NTFY_TOPIC": "my-topic"}, post=fake_post)
    assert calls[0][0] == "https://ntfy.sh/my-topic"
    assert calls[0][1]["data"] == "hi".encode()
    assert not notify.send_ntfy("hi", env={}, post=fake_post)
    assert not notify.send_telegram("hi", env={}, post=fake_post)
