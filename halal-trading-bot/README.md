# Halal paper-trading bot

A bot that hunts for repeating market habits, tries hard to disprove them, and trades **pretend money only**. It is based on the 8-page "AI Trading Desk" blueprint, with everything forbidden by strict Islamic trading rules removed.

There is no code here that can place a real order. This is not financial advice, and it is not a fatwa. **Read [halal/RULINGS.md](halal/RULINGS.md) first**: scholars disagree about crypto itself.

## First night's result (2026-12-31)

**No strategy earned approval.** 14 ideas went in:

| Stage | Ideas stopped | Which |
|---|---|---|
| Halal gate | 4 | funding income, shorting unlocks, leveraged rebounds, stablecoin yield |
| Scoring, under 9/12 | 6 | Bitcoin-leads, evening drift, options expiry, funding reset, month turn, US open |
| Napkin test | 4 | crash rebound, weekend dip, round numbers, slow trend |

- **Crash rebound**, the blueprint's headline idea, lost money: -17.7% of the account over seven years.
- **Slow trend** (buy a new 50-day high, hold 20 days) failed the quick napkin test but passed the larger ones. It stays buried, but the bot follows it with imaginary trades. It depends on a few big winners and lost in 2018 and 2022.
- The hidden 25% of history was never opened.

Every run is in `reports/trials.csv`; reasons are in `ideas/graveyard.md`.

## Where to look

| File | What it tells you |
|---|---|
| `reports/brief.md` | Morning note with at most 3 decisions for you |
| `ideas/graveyard.md` | Every dead idea and why it died |
| `reports/skipped.csv` | Imaginary trades and how they turned out |

## Your controls

- **Emergency stop:** create a file called `STOP.flag` in this folder. New buys stop; exits still work. Only you can delete it.
- **Approve a strategy:** write `yes` in `reports/winners.csv`. Nothing trades without it.
- **Change limits:** edit `risk/risk_wall.py` or `halal/rules.json` yourself, for example on github.com. Claude is blocked from doing so.

## Risk limits

0.5% of the account per trade (the bot uses 0.25%), 0.5% per behaviour, 1.5% in total, 4 open trades. New buys stop after losing 1% in a day or 2.5% in a week. At 5% below its peak the bot creates `STOP.flag`.

## Running it

```sh
pip install -r requirements.txt
python data/market.py              # download price history, a few minutes
python -m unittest                 # every limit refusing an order
python -m engine.nightly           # catch up and write the brief
docker compose up -d --build       # always-on version, acts every hour on live prices
```

Use **either** the nightly catch-up **or** the always-on version on one copy of this folder, not both. Nightly fills use the real opening price of the next hour, a day after the event, with rules locked beforehand.

## Where this differs from the blueprint, and why

- **Fake "early" twins are used only for calendar ideas.** If a price jump is the trigger, an early twin already contains the jump, so the comparison would be rigged. Those ideas are compared with random ordinary moments instead.
- **Twins shift by the full holding time** when it is longer than 24 hours. Otherwise the fake trade is nearly the same trade.
- **The 24/7 part is hourly**, because every idea uses hourly or daily candles.

## Known weak spots

- The allowed coins were picked by regulators after they had already succeeded, which flatters old results. The faded-coin audit (`backtest/audit.py`) checks for this.
- "Ordinary moments" avoid all trigger periods, so for slow trend they lean towards weak markets and are easier to beat.
- The napkin test uses only 20 events. A useless idea still gets 12 of 20 right about one time in four, and a good idea with rare big wins can fail.
- The backtest has no history of bid-ask spreads, so it charges three times normal slippage instead.
- The locks stop mistakes. They are not a vault.
