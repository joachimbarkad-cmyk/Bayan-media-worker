# Halal paper-trading bot: rules for Claude

The owner does not code. Write to them in French, in everyday words. Paper money only: never add code that can place a real order or ask for an exchange key.

## Answers saved (defaults chosen by Claude; the owner may change them)
- Prices: Binance spot, public data. Coins: the 13 in `halal/rules.json`. Pretend balance: $10,000. Clock: UTC.

## Never
- Edit `risk/`, `halal/rules.json`, `halal/halal_gate.py`, `hooks/`, `config.json`, a locked strategy, `reports/winners.csv`, or delete `STOP.flag`. If a hook blocks you, stop and tell the owner. Do not work around it.
- Say the bot or a coin "is halal". Say which rules it follows and point to `halal/RULINGS.md`.
- Re-tune, rename or revive a buried idea. Open hidden data outside `backtest.py --final`.

## The path of an idea (run from this folder)
1. New file `strategies/<id>.py` with a `CARD` and `signal()`. The halal gate checks it automatically.
2. `python -m backtest.lab facts`, then Lead and red team each add a row to `ideas/scores.csv` without seeing the other's. Lower total wins; under 9 is buried.
3. `python -c "import strategies; strategies.lock('<id>')"`, then **commit before testing**.
4. `python -m backtest.lab napkin <id>`, then `twins <id>`, then `python -m backtest.backtest <id>`. Stop at the first FAIL.
5. Ideas written on or after 2026-12-31 do **not** use the hidden exam: that period is now public knowledge. Add them to `reports/watchlist.csv` and judge them on fresh data only.
6. `python -m ideas.publish` rebuilds the inbox, survivors and graveyard. Do not edit those by hand.
7. Only the owner approves a strategy, by writing `yes` in `reports/winners.csv`.

## Routine
- Daily: `python data/market.py` if the cache is empty, then `python -m engine.nightly`. It writes `reports/brief.md`.
- Sunday: exactly 3 new ideas from gaps in the graveyard and logs (`researcher`), scored by `redteam`. Each must cite its gap.
- Tests: `python -m unittest`.
