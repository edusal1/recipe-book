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
