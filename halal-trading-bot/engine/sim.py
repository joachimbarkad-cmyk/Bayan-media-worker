"""The one simulator. The backtest and the paper bot both run this exact code.

Each hour has two halves:
  open_hour : timed exits, then new buys, at the candle's opening price
  close_hour: stops checked against the candle's low, then the account is valued
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

from halal.halal_gate import check_buy, check_sell
from risk import risk_wall

CONFIG = json.loads((Path(__file__).parents[1] / "config.json").read_text())


def cost(coin, mult=None):
    s = CONFIG["normal_slippage"]
    return CONFIG["fee"] + s.get(coin, s["default"]) * (CONFIG["test_slippage_multiplier"] if mult is None else mult)


def order_id(strategy, coin, signal_time):
    """Same signal, same ID, for ever. This is what prevents duplicates after a restart."""
    return hashlib.sha256(f"{strategy}|{coin}|{pd.Timestamp(signal_time).isoformat()}".encode()).hexdigest()[:12]


def new_state(balance):
    return dict(cash=balance, equity=balance, peak=balance, day=None, week=None, day_start=balance, week_start=balance,
                day_low=balance, week_low=balance, stop_peak=balance, breach=False, owned={},
                max_dd=0.0, positions=[], trades=[], imaginary=[], skipped=[], seen={}, would_stop=None)


def _value(st, px):
    return st["cash"] + sum(p["qty"] * px.get(p["coin"], p["last"]) for p in st["positions"])


def _mark(st, px):
    for p in st["positions"]:
        p["last"] = px.get(p["coin"], p["last"])
    st["equity"] = _value(st, px)
    st["peak"] = max(st["peak"], st["equity"])
    st["day_low"], st["week_low"] = min(st["day_low"], st["equity"]), min(st["week_low"], st["equity"])
    st["stop_peak"] = max(st["stop_peak"], st["equity"])
    if risk_wall.drawdown_hit(st["equity"], st["stop_peak"]):
        st["breach"] = True                      # remembered even if price recovers before the next hour
    st["max_dd"] = max(st["max_dd"], 1 - st["equity"] / st["peak"])


def _finish(p, t, price, why):
    out = price * (1 - p["cost"])
    paid = p["entry"] * (1 + p["cost"])
    return {**{k: p[k] for k in ("id", "strategy", "family", "coin", "signal_time", "entry_time", "entry", "stop", "qty")},
            "exit_time": str(t), "exit": float(price), "why": why, "pnl": float(p["qty"] * (out - paid)), "ret": float(out / paid - 1),
            "moved_as_predicted": bool(price > p["entry"])}


def _exit(st, p, t, price, why):
    refused = check_sell(p["qty"], st["owned"].get(p["coin"], 0.0))
    if refused:
        raise RuntimeError(refused)
    st["owned"][p["coin"]] -= p["qty"]
    if not any(q["coin"] == p["coin"] for q in st["positions"] if q is not p):
        del st["owned"][p["coin"]]
    st["cash"] += p["qty"] * price * (1 - p["cost"])
    st["positions"].remove(p)
    st["trades"].append(_finish(p, t, price, why))


def roll_clock(st, t):
    day, week = f"{t:%Y-%m-%d}", f"{t:%G-W%V}"
    if st["day"] != day:
        st["day"], st["day_start"], st["day_low"] = day, st["equity"], st["equity"]
    if st["week"] != week:
        st["week"], st["week_start"], st["week_low"] = week, st["equity"], st["equity"]


def open_hour(st, t, opens, signals, stop_flag=False, on_stop=None, blocked=None, spreads=None):
    """signals: dicts with strategy, family, coin, signal_time, stop_frac, hold_h.
    blocked(signal) may return a reason for skipping (not approved, expired, stale price...).
    on_stop() is called when the 5% drawdown line is crossed (it creates STOP.flag)."""
    _mark(st, opens)
    roll_clock(st, t)
    for p in [p for p in st["positions"] if t >= pd.Timestamp(p["exit_due"])]:
        _exit(st, p, t, opens.get(p["coin"], p["last"]), "time")
    for p in [p for p in st["imaginary"] if t >= pd.Timestamp(p["exit_due"])]:
        st["imaginary"].remove(p)
        st["skipped"].append({**_finish(p, t, opens.get(p["coin"], p["last"]), "time"), "skip_reason": p["skip_reason"]})
    _mark(st, opens)
    if st["breach"]:
        st["would_stop"] = st["would_stop"] or str(t)
        st["breach"], st["stop_peak"] = False, st["equity"]     # once a person clears the flag, count from here
        if on_stop:
            on_stop(); stop_flag = True
    for s in signals:
        oid = order_id(s["strategy"], s["coin"], s["signal_time"])
        if oid in st["seen"] or s["coin"] not in opens:
            continue
        px, c = opens[s["coin"]], cost(s["coin"])
        pos = dict(id=oid, strategy=s["strategy"], family=s["family"], coin=s["coin"], signal_time=str(s["signal_time"]),
                   entry_time=str(t), entry=px, stop=px * (1 - s["stop_frac"]), cost=c, last=px,
                   exit_due=str(t + pd.Timedelta(hours=s["hold_h"])))
        why = blocked(s) if blocked else ""
        qty = 0.0
        if not why:
            sp, med = (spreads or {}).get(s["coin"], (None, None))
            qty, why = risk_wall.check_entry(
                dict(coin=s["coin"], strategy=s["strategy"], family=s["family"], entry=px, stop=pos["stop"], cost=c,
                     risk_frac=CONFIG["risk_per_trade"], spread=sp, median_spread=med),
                dict(equity=st["equity"], cash=st["cash"], day_start=st["day_start"], week_start=st["week_start"],
                     day_low=st["day_low"], week_low=st["week_low"],
                     positions=st["positions"], stop_flag=stop_flag))
            if qty > 0:
                why = check_buy(s["coin"], qty * px * (1 + c), st["cash"]) or ""
        if qty > 0 and not why:
            pos["qty"], pos["risk"] = qty, qty * risk_wall.unit_loss(px, pos["stop"], c)
            st["cash"] -= qty * px * (1 + c)
            st["owned"][s["coin"]] = st["owned"].get(s["coin"], 0.0) + qty
            st["positions"].append(pos)
            st["seen"][oid] = "taken"
        else:
            st["imaginary"].append({**pos, "qty": 0.0, "skip_reason": why})   # followed, never touches the balance
            st["seen"][oid] = why


def close_hour(st, t, bars):
    """bars: coin -> (open, low, close). A gap below the stop fills at the worse price."""
    for book in ("positions", "imaginary"):
        for p in list(st[book]):
            if p["coin"] in bars and bars[p["coin"]][1] <= p["stop"]:
                o = bars[p["coin"]][0]
                price = min(o, p["stop"])
                if book == "positions":
                    _exit(st, p, t, price, "stop")
                else:
                    st[book].remove(p)
                    st["skipped"].append({**_finish(p, t, price, "stop"), "skip_reason": p["skip_reason"]})
    _mark(st, {c: b[2] for c, b in bars.items()})
