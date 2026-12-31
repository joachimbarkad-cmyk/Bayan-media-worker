"""Pressure lifts after the monthly options expiry. Spot only: the bot never touches the options."""
import pandas as pd
CARD = dict(id="expiry_relief", family="derivative_calendar", kind="calendar", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="Bitcoin and Ether rise in the days after monthly options expire.",
    why="Hedgers who were holding price in place close their hedges once the options are gone.",
    trigger="Last Friday of the month, 08:00 UTC (public, fixed schedule).",
    wrong_if="The three days after expiry are no better than the same days shifted by one day.",
    source="Market folklore; no study confirmed tonight.",
    coins=["BTC", "ETH"], hold_h=72, params=dict())
def signal(df, btc, p=CARD["params"]):
    t = df.index
    return pd.Series((t.dayofweek == 4) & (t.hour == 7) & ((t + pd.Timedelta(days=7)).month != t.month), index=t)
