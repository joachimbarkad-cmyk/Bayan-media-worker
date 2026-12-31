"""New highs attract slow money."""
from .common import daily, on_day_close
CARD = dict(id="slow_trend", family="trend", kind="price", instrument="spot", side="buy", features=[], candle_h=24,
    behavior="A coin that closes at a new 50-day high keeps rising for weeks.",
    why="News spreads slowly and people wait for proof before buying, so buyers arrive over weeks, not at once.",
    trigger="Daily close is the highest close of the last 50 days.",
    wrong_if="The 20 days after a new high are no better than ordinary 20-day periods in the same season.",
    source="Donchian trend paper on a survivorship-free crypto dataset (Swiss Finance Institute rp2580); Han, Kang & Ryu find time-series momentum strong but concentrated in rising markets.",
    coins="ALL", hold_h=480, params=dict(high_days=50))
def signal(df, btc, p=CARD["params"]):
    d = daily(df)
    return on_day_close(d.close > d.close.shift(1).rolling(p["high_days"]).max(), df)
