"""Bitcoin jumps first; the others are noticed later."""
import numpy as np
CARD = dict(id="btc_leads", family="attention_lag", kind="price", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="After a big Bitcoin jump, a coin that has not moved yet catches up.",
    why="People watch Bitcoin first and turn to other coins afterwards.",
    trigger="Bitcoin rises over 3x its normal hourly move while the coin rises less than half as much as Bitcoin.",
    wrong_if="The lagging coins do no better than simply buying Bitcoin at the same moment.",
    source="Lead-lag idea; not confirmed in tonight's search.",
    coins="ALTS", hold_h=12, params=dict(btc_sigmas=3.0, lag_share=0.5))
def signal(df, btc, p=CARD["params"]):
    b = np.log(btc.close).diff(); s = b.rolling(168).std().shift(1)
    r = np.log(df.close).diff()
    b, s = b.reindex(df.index), s.reindex(df.index)
    return (b > p["btc_sigmas"] * s) & (r < p["lag_share"] * b)
