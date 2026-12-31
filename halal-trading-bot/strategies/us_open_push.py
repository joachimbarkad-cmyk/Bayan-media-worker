"""A strong first hour of the US session continues."""
import numpy as np
CARD = dict(id="us_open_push", family="session_open", kind="price", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="When the first US hour is strongly up, the rest of the US day follows.",
    why="Large US orders are split into pieces and worked through the day.",
    trigger="The 14:00-15:00 UTC hour rises more than 2x its normal hourly move.",
    wrong_if="Later hours after a strong open are no better than other afternoons.",
    source="Idea from the blueprint; intraday momentum is documented in US stocks, not confirmed for crypto tonight.",
    coins="ALL", hold_h=6, params=dict(rise_sigmas=2.0))
def signal(df, btc, p=CARD["params"]):
    r = np.log(df.close).diff()
    return (df.index.hour == 14) & (r > p["rise_sigmas"] * r.rolling(168).std().shift(1))
