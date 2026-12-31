"""Thin weekend selling that Monday's buyers repair."""
CARD = dict(id="weekend_dip", family="thin_weekend", kind="price", instrument="spot", side="buy", features=[], candle_h=1,
    behavior="A sharp weekend fall is partly undone on Monday.",
    why="Banks and funds are away at weekends, so a small seller moves price too far. Normal depth returns on Monday.",
    trigger="Price at Sunday 23:00-24:00 UTC closes at least 4% below Friday's 24:00 UTC close.",
    wrong_if="Mondays after a weekend fall do no better than other Mondays.",
    source="Quantpedia reports weekend returns behave differently from weekdays; no independent replication found.",
    coins="ALL", hold_h=24, params=dict(drop=0.04))
def signal(df, btc, p=CARD["params"]):
    t = df.index
    return (t.dayofweek == 6) & (t.hour == 23) & (df.close / df.close.shift(48) - 1 <= -p["drop"])
