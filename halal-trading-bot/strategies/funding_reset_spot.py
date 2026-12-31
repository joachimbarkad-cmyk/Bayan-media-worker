"""Selling pressure ends when the perpetual funding payment is made. Spot only: no perpetual is held."""
import pandas as pd
CARD = dict(id="funding_reset_spot", family="derivative_calendar", kind="calendar", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="Spot Bitcoin recovers in the hour or two after each funding time.",
    why="Traders who close positions to dodge the payment have finished by then.",
    trigger="Every day at 00:00, 08:00 and 16:00 UTC.",
    wrong_if="The two-hour move is smaller than trading costs.",
    source="Blueprint page 2 (funding resets).",
    coins=["BTC"], hold_h=2, params=dict())
def signal(df, btc, p=CARD["params"]):
    return pd.Series(df.index.hour % 8 == 7, index=df.index)
