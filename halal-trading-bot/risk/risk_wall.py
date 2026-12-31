"""Risk wall: plain code, no AI. Every paper entry passes through check_entry().

It can shrink or refuse an order. It never enlarges one. Exits are never blocked.
"""
MAX_RISK_PER_TRADE = 0.005    # 0.5% of the account
MAX_RISK_PER_FAMILY = 0.005   # strategies betting on the same behaviour share this
MAX_RISK_TOTAL = 0.015        # all open trades together
MAX_OPEN_TRADES = 4
MAX_SPREAD_RATIO = 3.0        # versus the 7-day median spread
DAILY_LOSS_LOCK = 0.01        # UTC day
WEEKLY_LOSS_LOCK = 0.025      # UTC week, starting Monday
DRAWDOWN_STOP = 0.05          # below the account peak: create STOP.flag


def unit_loss(entry, stop, cost):
    """Money lost per coin if the stop is hit, trading costs on both sides included."""
    return entry * (1 + cost) - stop * (1 - cost)


def drawdown_hit(equity, peak):
    return equity <= peak * (1 - DRAWDOWN_STOP) + 1e-9


def check_entry(order, acct):
    """order: coin, strategy, family, entry, stop, cost, risk_frac, spread, median_spread
    acct: equity, cash, day_start, day_low, week_start, week_low, positions [{coin,strategy,family,risk}], stop_flag
    Returns (quantity, reason). Quantity 0 means refused.
    """
    eq = acct["equity"]
    if acct["stop_flag"]:
        return 0.0, "STOP.flag is present"
    # The lowest value of the day/week counts, so a bounce does not reopen the lock.
    if min(eq, acct["day_low"]) <= acct["day_start"] * (1 - DAILY_LOSS_LOCK) + 1e-9:
        return 0.0, "daily lock: account lost 1% today"
    if min(eq, acct["week_low"]) <= acct["week_start"] * (1 - WEEKLY_LOSS_LOCK) + 1e-9:
        return 0.0, "weekly lock: account lost 2.5% this week"
    if len(acct["positions"]) >= MAX_OPEN_TRADES:
        return 0.0, "already 4 open trades"
    if any(p["coin"] == order["coin"] and p["family"] == order["family"] for p in acct["positions"]):
        return 0.0, "same behaviour already open on this coin"
    if not 0 < order["stop"] < order["entry"]:
        return 0.0, "no valid stop below the entry"
    sp, med = order.get("spread"), order.get("median_spread")
    if sp is not None and med and sp > MAX_SPREAD_RATIO * med:
        return 0.0, "spread is over 3x its 7-day median"

    wanted = min(order["risk_frac"], MAX_RISK_PER_TRADE) * eq
    family = sum(p["risk"] for p in acct["positions"] if p["family"] == order["family"])
    total = sum(p["risk"] for p in acct["positions"])
    room_family = MAX_RISK_PER_FAMILY * eq - family
    room_total = MAX_RISK_TOTAL * eq - total
    risk = min(wanted, room_family, room_total)
    if risk < wanted / 2:
        return 0.0, ("family limit: same behaviour already risks 0.5%" if room_family <= room_total
                     else "total limit: open trades already risk 1.5%")
    qty = risk / unit_loss(order["entry"], order["stop"], order["cost"])
    return min(qty, acct["cash"] / (order["entry"] * (1 + order["cost"]))), "ok"
