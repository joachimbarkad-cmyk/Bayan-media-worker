"""After forced selling, buy the exhausted drop."""
import numpy as np
CARD = dict(id="flush_rebound", family="forced_selling", kind="price", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="A sudden drop on very heavy volume bounces over the next day.",
    why="Leveraged traders are sold out by force, at any price. When the forced selling ends, patient cash buyers are paid for having waited.",
    trigger="One hour falls more than 4x its normal hourly move AND trades over 3x the 7-day average volume.",
    wrong_if="The day after such drops is no better than an ordinary day at the same hour.",
    source="Mean reversion in Bitstamp minute data (Ledger, Pitt). Against: K33 finds weak 30-day returns after liquidation spikes.",
    coins="ALL", hold_h=24, params=dict(drop_sigmas=4.0, volume_ratio=3.0))
def signal(df, btc, p=CARD["params"]):
    r = np.log(df.close).diff()
    return (r < -p["drop_sigmas"] * r.rolling(168).std().shift(1)) & (df.volume > p["volume_ratio"] * df.volume.rolling(168).mean().shift(1))
