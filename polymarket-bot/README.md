# Polymarket soccer value bot

Finds soccer markets on Polymarket where the price is lower than your fair price, bets a safe slice of your
bankroll, and puts the winnings back into the bankroll so stakes grow as it grows.
**It starts in paper mode**: real prices, pretend money.

## The strategy, in plain words

1. **You know soccer, so your numbers are the edge.** For each match you have a view on, write your chance
   in `picks.csv`, e.g. `Will Arsenal win,55%`.
2. Optionally the bot also compares against **Pinnacle's odds**, which are the sharpest in the world,
   with the bookmaker margin removed. That catches markets where Polymarket is simply mispriced.
3. It only bets when the price is **at least 5 points below fair**: buying YES at 0.48 when you think 55%.
   If YES looks too expensive, it checks whether NO is the cheap side.
4. **Stake size**: a quarter of the "Kelly" amount, with a floor at Polymarket's minimums and a hard cap of
   25% of the bankroll. Never more than 3 bets open at once.
5. Winnings are added to the bankroll, so stakes grow as it grows. That's the "keep trading the same $10" idea.

**What $10 means in practice:** Polymarket's minimum order is usually 5 shares and $1. With a $10 bankroll
and a 25% cap, the bot can only buy at prices up to $0.50 (5 x 0.50 = $2.50). So at first it backs
underdogs and draws, not favourites. As the bankroll grows, more markets open up. Expect swings: with
$2-ish bets, three losses in a row is normal.

**Where an expert's edge is real:** team news. Lineups come out about an hour before kickoff, and
injury or rotation news before that. Update `picks.csv` when you know something the market hasn't
priced yet. Polymarket soccer prices usually follow the big bookmakers closely, so "I think Arsenal will
win" is not an edge on its own. "Arsenal at 0.48 is too cheap because X" is.

## Setup (on your own computer, about 10 minutes)

Needs Python 3.11 or newer.

```bash
cd polymarket-bot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in what you use
```

## Using it

| Command | What it does |
|---|---|
| `python -m bot scan` | Shows matches with a fair price and what it would bet. Places nothing. |
| `python -m bot run` | Settles finished bets, then places new ones (paper or live). |
| `python -m bot loop --every 10` | Repeats `run` every 10 minutes until you stop it. |
| `python -m bot status` | Bankroll, open bets, recent results. |

Typical day: add your picks to `picks.csv`, run `scan` to check them, then leave `loop` running.

## Going live (only after 30+ paper bets that look good)

1. Fund your Polymarket account with $10 USDC.
2. On polymarket.com, export your private key (Settings). Put it in `.env` as `POLY_PRIVATE_KEY`, and put
   your Polymarket deposit/profile address in `POLY_FUNDER`. Anyone with this key can take your money:
   never share it, and never commit `.env`.
3. In `config.toml`, set `mode = "live"`. Set `signature_type` to 1 if you log in with email, or 2 for MetaMask.
4. Delete `state.json` so the live bankroll starts fresh at your real balance.
5. Winnings on Polymarket have to be claimed on the site once a market resolves ("Claim"). Do that before
   the bot counts on the cash.

Live orders are fill-and-kill: the bot takes whatever is available at its price and cancels the rest.
Check the first few live orders on the site to confirm the fills match what the bot logged.

## Phone alerts (optional)

Create a Telegram bot with @BotFather, get your chat id from @userinfobot, and put both in `.env`.
The bot then messages you every time it bets and every time a bet settles.

## Files

- `config.toml`: all the knobs (edge threshold, stake caps, leagues, paper or live)
- `picks.csv`: your probabilities
- `state.json`: the bankroll and bet history (created automatically)
- `bot/`: the code. `python -m pytest` runs the tests.
