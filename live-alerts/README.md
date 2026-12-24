# Live match alerts

Sends your phone a message on goals, yellow and red cards, the weather at kick-off, a half-time
report, and a full-time report. Data comes from API-Football. It sends facts only: no betting advice,
and it places no bets.

It can't tell you how players look or how the crowd feels. Those are judgements you make from watching.

## Setup (on your Mac, once)

1. Sign up at https://www.api-sports.io, choose the free **API-Football** plan, and copy your API key.
2. In the `live-alerts` folder, copy `.env.example` to `.env` (the same way you did for polymarket-bot).
3. Open `.env` and fill in:
   ```
   FOOTBALL_API_KEY=your key
   NTFY_TOPIC=polybot-c0366c271e26b4f1
   ```
4. Test your phone link:
   ```
   cd ~/Downloads/recipe-book-claude-vigilant-sagan-p6vdb7/live-alerts
   python3 alerts.py --test
   ```

## Running during a match

```
cd ~/Downloads/recipe-book-claude-vigilant-sagan-p6vdb7/live-alerts
python3 alerts.py
```

Leave the window open. It finds today's matches listed in `config.toml`, checks them every 2 minutes,
and stops after full time. Press Ctrl+C to stop it early.

## Limits to know

- The free API-Football plan allows about 100 requests a day. Two matches checked every 2 minutes use
  most of that. To check less often, raise `poll_seconds` in `config.toml`.
- Each match must be in the API's data for today. If the script says it found nothing, check the team names in `config.toml`.
- Live data can lag the TV broadcast by a few seconds to a minute.

## Automatic scanner (no team names needed)

`python3 scanner.py` finds today's games in the leagues listed in `config.toml` (Premier League, La Liga,
Serie A, Bundesliga, Ligue 1, Champions League), and watches each one through the match.

- **Daily cap:** the scanner stops at 95 API-Football requests per UTC day. The count resets at 00:00 UTC.
  The count is saved in `usage.json`. It also stops if API-Football reports fewer than 5 requests left.
- **Per match:** about 1 request every 3 minutes, from 10 minutes before kick-off to 150 minutes after,
  plus 2 requests each for the half-time and full-time stats.
- **Leagues:** the league ids in `config.toml` are API-Football's. The first run prints the games it finds,
  so check they're the right leagues.

Run it on match day, a little before the first kick-off. Keep the window open.
