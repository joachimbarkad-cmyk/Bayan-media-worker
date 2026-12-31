"""Event studies on the first 75% of history: the 10-minute napkin test and the fake-twin test.

Usage: python -m backtest.lab facts | napkin <id> | twins <id>
Every run writes itself to reports/trials.csv, so failed attempts still count.
"""
import csv
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import strategies
from data import market
from engine.sim import cost
from halal.halal_gate import check_idea
from strategies.common import stop_fraction

ROOT = Path(__file__).parents[1]
DAY = 24
RANK = ["BTC", "ETH", "XRP", "SOL", "LTC", "ADA", "BCH", "LINK", "DOT", "AVAX", "POL", "ATOM", "XLM"]


def log_trial(idea, stage, passed, detail):
    f = ROOT / "reports/trials.csv"
    new = not f.exists()
    with f.open("a", newline="") as h:
        w = csv.writer(h)
        if new:
            w.writerow(["utc_time", "idea", "stage", "result", "detail"])
        w.writerow([f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}", idea, stage, "PASS" if passed else "FAIL", detail])


def prepare(sid, part="research"):
    """coin -> (candles, stop distances, event candles, every trigger candle). Repeat triggers inside one holding period are one event."""
    m = strategies.get(sid)
    refused = check_idea({**m.CARD, "coins": m.COINS})
    if refused:
        raise SystemExit(f"halal gate: {refused}")
    btc, out = market.load("BTC", part), {}
    for c in m.COINS:
        df = market.load(c, part)
        sig = np.asarray(m.signal(df, btc)).astype(bool) & (df.volume.to_numpy() > 0)
        stop = stop_fraction(df, m.CARD["hold_h"]).to_numpy()
        keep, nxt = [], 0
        for i in np.flatnonzero(sig & ~np.isnan(stop)):
            if i >= nxt:
                keep.append(i); nxt = i + m.CARD["hold_h"]
        out[c] = (df, stop, np.array(keep, dtype=int), np.flatnonzero(sig))
    return m, btc, out


def trade(df, stop, i, hold, c, delay=0):
    """Net return of buying the candle after i. None if history ends first."""
    a = i + 1 + delay
    b = a + hold
    if i < 0 or b >= len(df) or np.isnan(stop[i]):
        return None
    o, l = df.open.values, df.low.values
    s = o[a] * (1 - stop[i])
    hit = np.flatnonzero(l[a:b] <= s)
    x = min(s, o[a + hit[0]]) if len(hit) else o[b]
    return x * (1 - c) / (o[a] * (1 + c)) - 1


def clear_of(triggers, j, hold):
    """True if holding from j shares no hour with a trade from any real trigger."""
    return not np.any(np.abs(triggers - j) < hold)


def ordinary(rng, df, stop, i, triggers, hold, n):
    """Trigger-free moments: same coin, same hour of day, within 90 days either side."""
    k = np.setdiff1d(np.arange(-90, 91), [0])
    pos = i + k * DAY
    pos = pos[(pos >= 0) & (pos + hold + 1 < len(df))]
    pos = pos[[clear_of(triggers, p, hold) for p in pos]] if len(pos) else pos
    pos = pos[~np.isnan(stop[pos])]
    return rng.choice(pos, min(n, len(pos)), replace=False) if len(pos) else pos


def napkin(sid):
    m, _, data = prepare(sid)
    hold, rng = m.CARD["hold_h"], np.random.default_rng(7)
    ev = sorted(((data[c][0].index[i], RANK.index(c), c, i) for c in data for i in data[c][2]), key=lambda e: (e[0], e[1]))
    picked = []                                    # one crash hits every coin: count each holding period once
    for t, _, c, i in ev:
        if (not picked or t >= picked[-1][0] + pd.Timedelta(hours=hold)) and trade(data[c][0], data[c][1], i, hold, cost(c)) is not None:
            picked.append((t, c, i))
    picked = picked[-20:]
    real, ctrl = [], []
    for t, c, i in picked:
        df, stop, _, triggers = data[c]
        real.append(trade(df, stop, i, hold, cost(c)))
        ctrl += [trade(df, stop, j, hold, cost(c)) for j in ordinary(rng, df, stop, i, triggers, hold, 1)]
    gross = [r + 2 * cost(c) for r, (_, c, _) in zip(real, picked)]
    up, med, base = sum(g > 0 for g in gross), np.median(real), np.median(ctrl)
    ok = len(real) == 20 and up >= 12 and med > 0 and med > base
    detail = f"{up}/{len(real)} moved up; median after costs {med:+.2%} vs ordinary {base:+.2%}; {picked[0][0]:%Y-%m-%d} to {picked[-1][0]:%Y-%m-%d}"
    log_trial(sid, "napkin", ok, detail)
    return ok, detail


def twins(sid):
    """Calendar ideas: fake events 24h early and 24h late (or one full holding time, if longer).
    Price-triggered ideas: the late twin, plus random ordinary moments. An 'early' twin of a price trigger
    already contains the move that caused the trigger, so it would be a rigged comparison (see README)."""
    m, btc, data = prepare(sid)
    hold, rng = m.CARD["hold_h"], np.random.default_rng(7)
    calendar, shift = m.CARD["kind"] == "calendar", max(DAY, -(-hold // DAY) * DAY)
    real, early, late, normal, mkt, when = [], [], [], [], [], []
    bstop = stop_fraction(btc, hold).to_numpy()
    for c, (df, stop, events, triggers) in data.items():
        off = btc.index.get_loc(df.index[0])
        for i in events:
            r = trade(df, stop, i, hold, cost(c))
            if r is None:
                continue
            real.append(r); when.append(df.index[i])
            if calendar and clear_of(triggers, i - shift, hold):
                early.append(trade(df, stop, i - shift, hold, cost(c)))
            if i + shift < len(df) and clear_of(triggers, i + shift, hold):
                late.append(trade(df, stop, i + shift, hold, cost(c)))
            js = ordinary(rng, df, stop, i, triggers, hold, 10)
            normal += [trade(df, stop, j, hold, cost(c)) for j in js]
            if c != "BTC":
                mkt.append((r, trade(btc, bstop, i + off, hold, cost("BTC"))))
    mean = lambda x: float(np.mean([v for v in x if v is not None])) if any(v is not None for v in x) else float("nan")
    avg = mean(real)
    tests = {"late twin": mean(late)}
    tests["early twin" if calendar else "ordinary moments"] = mean(early) if calendar else mean(normal)
    fails = [] if avg > 0 else ["average result after costs is not positive"]
    fails += [f"does not beat {k} ({v:+.3%})" for k, v in tests.items() if not avg > v and not np.isnan(v)]
    untestable = [k for k, v in tests.items() if np.isnan(v)]
    fails += [f"no clean {k} exists (fake dates overlap real ones)" for k in untestable]
    pairs = [(a, b) for a, b in mkt if b is not None]
    if pairs:
        a, b = np.mean(pairs, axis=0)
        tests["Bitcoin same window"] = b
        if not a > b:
            fails.append(f"does not beat buying Bitcoin at the same time ({a:+.3%} vs {b:+.3%})")
    block = pd.DatetimeIndex(when).as_unit("s").asi8 // (3600 * max(hold, DAY))
    by_day = pd.Series(real).groupby(block).mean()   # coins move together, so judge separate periods, not trades
    t = by_day.mean() / (by_day.std() / np.sqrt(len(by_day)))
    detail = f"{len(real)} trades in {len(by_day)} separate periods; average {avg:+.3%} after costs (t={t:.1f}); " + \
             ", ".join(f"{k} {v:+.3%}" for k, v in tests.items()) + ("; " + "; ".join(fails) if fails else "")
    log_trial(sid, "twins", not fails, detail)
    return not fails, detail


def facts():
    """For scoring only: how many events, and how big moves are versus costs. Says nothing about direction."""
    rows = []
    for sid in strategies.all_ids():
        m, _, data = prepare(sid)
        size = [abs(df.open.values[i + 1 + m.CARD["hold_h"]] / df.open.values[i + 1] - 1)
                for df, _, ev, _ in data.values() for i in ev if i + 1 + m.CARD["hold_h"] < len(df)]
        days = {df.index[i].date() for df, _, ev, _ in data.values() for i in ev}
        rows.append(dict(idea=sid, events=sum(len(d[2]) for d in data.values()), separate_days=len(days),
                         typical_move=f"{np.median(size):.2%}", round_trip_cost=f"{2 * np.mean([cost(c) for c in data]):.2%}"))
    d = pd.DataFrame(rows)
    d.to_csv(ROOT / "reports/facts.csv", index=False)
    return d.to_string(index=False)


if __name__ == "__main__":
    cmd, ids = sys.argv[1], sys.argv[2:]
    if cmd == "facts":
        print(facts())
    else:
        for sid in ids:
            ok, detail = {"napkin": napkin, "twins": twins}[cmd](sid)
            print("PASS" if ok else "FAIL", sid, "|", detail)
