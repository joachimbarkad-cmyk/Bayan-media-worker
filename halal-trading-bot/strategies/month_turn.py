"""Money arrives around the first of the month."""
import pandas as pd
CARD = dict(id="month_turn", family="month_flows", kind="calendar", instrument="spot", side="buy", features=[], candle_h=24,
    behavior="Prices rise from the last day of the month into the first days of the next.",
    why="Salaries, savings plans and fund contributions are invested around the same dates every month.",
    trigger="Close of the second-to-last UTC day of each month.",
    wrong_if="Those four days are no better than the days just before or after.",
    source="Turn-of-month effect is documented in stocks; not confirmed for crypto tonight.",
    coins="ALL", hold_h=96, params=dict())
def signal(df, btc, p=CARD["params"]):
    return pd.Series((df.index.hour == 23) & ((df.index + pd.Timedelta(days=2)).day == 1), index=df.index)
