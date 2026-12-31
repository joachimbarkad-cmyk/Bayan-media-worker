"""The two hours after New York closes."""
import pandas as pd
CARD = dict(id="evening_drift", family="session_clock", kind="calendar", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="Bitcoin tends to rise between 21:00 and 23:00 UTC.",
    why="US stock markets have closed and day traders have finished selling, so the remaining flow is mostly buyers.",
    trigger="Every day at 21:00 UTC.",
    wrong_if="The two-hour gain is smaller than the cost of buying and selling.",
    source="Padysak & Vojtko, Quantpedia, Gemini data 2015-2022 (in-sample).",
    coins=["BTC"], hold_h=2, params=dict(entry_hour=21))
def signal(df, btc, p=CARD["params"]):
    return pd.Series(df.index.hour == p["entry_hour"] - 1, index=df.index)
