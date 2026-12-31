"""Stops bunched under a round number get swept, then price climbs back."""
import numpy as np
CARD = dict(id="round_reclaim", family="round_numbers", kind="price", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="Price dips under a big round number, triggers the stops there, and recovers.",
    why="People place stop orders just under round prices. Once those are used up, the extra sellers are gone.",
    trigger="Price was above a round level for the previous 24 hours, dips below it, and closes back above within the same hour.",
    wrong_if="Reclaims of round levels do no better than ordinary hours.",
    source="Round-number clustering is well known in currencies; no crypto study confirmed in tonight's search.",
    coins="ALL", hold_h=24, params=dict(quiet_hours=24))
def signal(df, btc, p=CARD["params"]):
    step = 10.0 ** np.floor(np.log10(df.close.shift(1))) / 2          # 50,000 / 55,000 ; 100 / 150 ; 0.50 / 0.55
    level = np.round(np.floor(df.close.shift(1) / step) * step, 9)
    calm = df.low.shift(1).rolling(p["quiet_hours"]).min() > level
    return calm & (df.low < level) & (df.close > level)
