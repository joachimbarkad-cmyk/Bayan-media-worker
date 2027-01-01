"""Paper engine. Plain Python, no AI, pretend money. There is no code here that can place a real order.

  python -m engine.paper_engine catchup   replay every closed candle since last time (public archive, about a day behind)
  python -m engine.paper_engine loop      always-on: acts at the start of every hour on live public prices
  python -m engine.paper_engine status    show the account
"""
import csv
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import strategies
from data import market
from engine import sim
from halal.halal_gate import COINS, check_idea
from strategies.common import stop_fraction

ROOT = Path(os.environ.get("BOT_HOME", Path(__file__).parents[1]))
REPORTS = ROOT / "reports"
STATE = REPORTS / "paper_state.json"
STOP = ROOT / "STOP.flag"
STALE_SECONDS = 60
REVIEW_EVERY = 20
HOUR = pd.Timedelta(hours=1)
WARMUP = 24 * 120                      # candles needed before signals are trusted


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    start = pd.Timestamp.now(tz="UTC").floor("D")
    return {**sim.new_state(sim.CONFIG["start_balance"]), "started": str(start), "next_open": str(start), "next_close": str(start),
            "paused": {}, "spreads": {}}


def save(st):
    """The state file is the single source of truth and is replaced in one step, so a crash can never half-write it.
    The CSVs are rebuilt from it, which is why a restart cannot create duplicates."""
    REPORTS.mkdir(exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    with tmp.open("w") as f:
        json.dump(st, f, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, STATE)
    base = ["id", "strategy", "family", "coin", "signal_time", "entry_time", "entry", "stop", "exit_time", "exit", "why", "ret", "moved_as_predicted"]
    for name, rows, cols in (("paper_trades.csv", st["trades"], base + ["qty", "pnl"]), ("skipped.csv", st["skipped"], base + ["skip_reason"])):
        t = REPORTS / (name + ".tmp")
        with t.open("w", newline="") as f:
            w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
        os.replace(t, REPORTS / name)


def roster():
    """(approved, watched). Approved needs your 'yes' in winners.csv AND unchanged rules."""
    approved, watched = set(), set()
    f = REPORTS / "winners.csv"
    if f.exists():
        for r in csv.DictReader(f.open()):
            if r["approved_by_you"].strip().lower() == "yes" and r["rules_fingerprint"] == strategies.fingerprint(r["idea"]):
                approved.add(r["idea"])
            else:
                watched.add(r["idea"])
    f = REPORTS / "watchlist.csv"
    if f.exists():
        watched |= {r["idea"] for r in csv.DictReader(f.open())}
    return approved, watched - approved


def signals_at(t, candles, ids):
    """Signals from candles that closed exactly at t. Uses nothing newer."""
    out, seen = [], t - HOUR
    btc = candles["BTC"][candles["BTC"].index <= seen].tail(WARMUP)
    for sid in ids:
        m = strategies.get(sid)
        if check_idea({**m.CARD, "coins": m.COINS}):
            continue
        for c in m.COINS:
            if c not in candles:
                continue
            df = candles[c][candles[c].index <= seen].tail(WARMUP)
            if not len(df) or df.index[-1] != seen or df.volume.iloc[-1] <= 0:
                continue
            if bool(np.asarray(m.signal(df, btc))[-1]):
                sf = stop_fraction(df, m.CARD["hold_h"]).iloc[-1]
                if not np.isnan(sf):
                    out.append(dict(strategy=sid, family=m.CARD["family"], coin=c, signal_time=seen, stop_frac=float(sf), hold_h=m.CARD["hold_h"]))
    return out


def make_stop():
    if not STOP.exists():
        STOP.write_text(f"Created by the risk wall at {pd.Timestamp.now(tz='UTC')}: the account fell 5% from its peak.\nOnly a person may delete this file.\n")


def blocker(st, approved, extra=lambda s: ""):
    def why(s):
        if s["strategy"] not in approved:
            return "not approved by you (watching only)"
        if s["strategy"] in st["paused"]:
            return "strategy paused: " + st["paused"][s["strategy"]]
        return extra(s)
    return why


def one_per_period(st, sigs):
    """Repeat triggers inside one holding period are one event: exactly the rule the backtest uses."""
    out, last = [], st.setdefault("last_signal", {})
    for s in sigs:
        k = f"{s['strategy']}|{s['coin']}"
        if k not in last or s["signal_time"] >= pd.Timestamp(last[k]) + pd.Timedelta(hours=s["hold_h"]):
            last[k] = str(s["signal_time"])
            out.append(s)
    return out


def review(st):
    """After every 20 closed trades, pause a strategy that has stopped working."""
    for sid in {t["strategy"] for t in st["trades"]} - set(st["paused"]):
        done = [t for t in st["trades"] if t["strategy"] == sid]
        if done and len(done) % REVIEW_EVERY == 0:
            last = done[-REVIEW_EVERY:]
            hits, avg = sum(t["moved_as_predicted"] for t in last), statistics.mean(t["ret"] for t in last)
            if hits < REVIEW_EVERY / 2 and avg < 0:
                st["paused"][sid] = f"{hits}/20 moved as predicted, average {avg:+.2%} after costs, up to trade {last[-1]['id']}"


def do_open(st, t, candles, opens, extra=lambda s: "", spreads=None):
    approved, watched = roster()
    sigs = one_per_period(st, signals_at(t, candles, sorted(approved | watched)))
    sim.open_hour(st, t, opens, sigs, STOP.exists(), make_stop, blocker(st, approved, extra), spreads)
    st["next_open"] = str(t + HOUR)
    review(st)


def do_close(st, t, candles):
    bars = {c: tuple(float(x) for x in d.loc[t, ["open", "low", "close"]]) for c, d in candles.items() if t in d.index}
    sim.close_hour(st, t, bars)
    st["next_close"] = str(t + HOUR)
    review(st)


def advance(st, candles, until, extra=lambda s: ""):
    """Process each fully closed hour before `until`, in order, saving once at the end of each hour with activity."""
    t = pd.Timestamp(st["next_close"])
    while t < until:
        if pd.Timestamp(st["next_open"]) <= t:
            do_open(st, t, candles, {c: float(d.loc[t, "open"]) for c, d in candles.items() if t in d.index}, extra)
        do_close(st, t, candles)
        t += HOUR
    save(st)


def catchup():
    st = load_state()
    with ThreadPoolExecutor(4) as ex:                    # one file per coin, so these cannot clash
        list(ex.map(market.update, COINS))
    candles = {c: market.load(c, "paper") for c in COINS}
    until = min(d.index[-1] for d in candles.values()) + HOUR
    before = st["next_close"]
    advance(st, candles, until)
    save(st)
    print(f"processed {before} -> {st['next_close']}")
    status(st)


def quotes(st, coins, now):
    """Fresh open price and spread per coin. Leaves out any coin whose last trade is over 60 seconds old."""
    good, spreads = {}, {}
    for c in coins:
        try:
            bid, ask, last = market.live_quote(c)
        except Exception as e:
            print("quote failed", c, type(e).__name__); continue
        if (now() - last).total_seconds() > STALE_SECONDS or not 0 < bid <= ask:
            continue
        hist = st["spreads"].setdefault(c, [])
        spread = (ask - bid) / ask
        spreads[c] = (spread, statistics.median(hist) if len(hist) >= 24 else 2 * (sim.cost(c, 1) - sim.CONFIG["fee"]))
        hist.append(spread); del hist[:-168]            # one reading an hour, seven days
        good[c] = ask
    return good, spreads


def tick(st, now=lambda: pd.Timestamp.now(tz="UTC")):
    """One live step. Safe to call at any time and after any crash."""
    candles = {}
    for c in COINS:
        try:
            candles[c] = market.live_candles(c)
        except Exception as e:
            print("candles failed", c, type(e).__name__)
    if "BTC" not in candles:
        print("no Bitcoin candles; nothing done"); return False
    history = {}
    for c, d in candles.items():                         # long warm-up from the archive, recent hours from live
        f = market.CACHE / f"{c}.pkl"
        old = pd.read_pickle(f) if f.exists() else d.iloc[:0]
        history[c] = pd.concat([old[old.index < d.index[0]], d])
    hour = now().floor("h")
    held = {p["coin"] for p in st["positions"] + st["imaginary"]}
    if held - set(candles):
        print("missing candles for a coin we hold; waiting"); return False
    # Hours that passed while the bot was off: exits still happen, entries are too late.
    advance(st, history, hour, lambda s: "expired: the bot was offline at entry time")
    if pd.Timestamp(st["next_open"]) <= hour:
        late = (now() - hour).total_seconds() > STALE_SECONDS * 5
        good, spreads = quotes(st, candles, now)
        opens = {c: float(d.loc[hour, "open"]) for c, d in history.items() if hour in d.index}
        opens.update(good)
        def extra(s):
            if late: return "expired: more than 5 minutes after the candle opened"
            if s["coin"] not in good: return "price older than 60 seconds"
            return ""
        do_open(st, hour, history, opens, extra, spreads)
        save(st)
    return True


def loop():
    for c in COINS:                                      # warm-up history
        market.update(c)
    st, refreshed = load_state(), pd.Timestamp.now(tz="UTC").date()
    while True:
        try:
            if pd.Timestamp.now(tz="UTC").date() != refreshed:
                refreshed = pd.Timestamp.now(tz="UTC").date()
                for c in COINS:
                    market.update(c)
            ok = tick(st)
        except Exception as e:                           # reload the last good state and try again
            print("tick failed:", type(e).__name__, e); ok = False
        if not ok:
            st = load_state()
        now = time.time()
        time.sleep((3600 - now % 3600) + 5 if ok else 60)


def status(st=None):
    st = st or load_state()
    approved, watched = roster()
    print(f"paper account ${st['equity']:,.2f} (started with ${sim.CONFIG['start_balance']:,}); worst fall {st['max_dd']:.2%}")
    print(f"open {len(st['positions'])}, closed {len(st['trades'])}, imaginary open {len(st['imaginary'])}, skipped and finished {len(st['skipped'])}")
    print(f"approved: {sorted(approved) or 'none'}; watching: {sorted(watched) or 'none'}; paused: {st['paused'] or 'none'}; STOP.flag: {STOP.exists()}")


if __name__ == "__main__":
    {"catchup": catchup, "loop": loop, "status": status}[sys.argv[1]]()
