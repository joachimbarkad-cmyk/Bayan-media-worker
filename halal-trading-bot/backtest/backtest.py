"""Backtest gates. Plain Python, no AI.

  python -m backtest.backtest <id>           three periods inside the first 75%
  python -m backtest.backtest --final <id>   the hidden 25%: one look per idea, ever
"""
import csv
import datetime as dt
import sys

import numpy as np
import pandas as pd

import strategies
from backtest.lab import ROOT, log_trial, prepare
from data import market
from engine import sim

LEDGER = ROOT / "reports/holdout_ledger.csv"
MIN_TRADES, MIN_HIDDEN, MIN_PF, MAX_DD = 120, 30, 1.2, 0.08


def run(sid, start, end, part, delay=0):
    """Replay the paper bot from start to end with one strategy. STOP.flag is reported, not enforced,
    so the whole period is measured."""
    m, _, data = prepare(sid, part)
    hours = pd.date_range(start, end, freq="h", inclusive="left")
    step = pd.Timedelta(hours=1 + delay * m.CARD["candle_h"])
    signals, bars = {}, {}
    for c, (df, stop, events, _) in data.items():
        d = df[(df.index >= start) & (df.index < end)]
        bars[c] = dict(zip(d.index, zip(d.open, d.low, d.close)))
        for i in events:
            t = df.index[i] + step
            if start <= t and t + pd.Timedelta(hours=m.CARD["hold_h"]) < end:
                signals.setdefault(t, []).append(dict(strategy=sid, family=m.CARD["family"], coin=c, signal_time=df.index[i],
                                                      stop_frac=float(stop[i]), hold_h=m.CARD["hold_h"]))
    st = sim.new_state(sim.CONFIG["start_balance"])
    for t in hours:
        if t not in signals and not st["positions"]:
            st["imaginary"].clear()
            sim.roll_clock(st, t)
            continue
        b = {c: x[t] for c, x in bars.items() if t in x}
        sim.open_hour(st, t, {c: x[0] for c, x in b.items()}, signals.get(t, []))
        st["imaginary"].clear()                       # skipped signals are only tracked in paper trading
        sim.close_hour(st, t, b)
    return st


def stats(trades, st=None):
    pnl = np.array([t["pnl"] for t in trades])
    loss = -pnl[pnl < 0].sum()
    return dict(n=len(pnl), net=pnl.sum() / sim.CONFIG["start_balance"] if len(pnl) else 0.0,
                pf=(pnl[pnl > 0].sum() / loss if loss else float("inf")) if len(pnl) else 0.0,
                dd=st["max_dd"] if st else None)


def show(s):
    return f"{s['n']} trades, {s['net']:+.2%} of account, profit factor {s['pf']:.2f}" + (f", worst fall {s['dd']:.1%}" if s["dd"] is not None else "")


def research(sid):
    m = strategies.get(sid)
    start = pd.Timestamp("2017-08-17", tz="UTC") + pd.Timedelta(days=30)
    cut = market.split_date()
    st = run(sid, start, cut, "research")
    whole = stats(st["trades"], st)
    third = (cut - start) / 3
    parts = [stats([t for t in st["trades"] if start + third * k <= pd.Timestamp(t["entry_time"]) < start + third * (k + 1)]) for k in range(3)]
    fails = []
    if sum(p["net"] > 0 for p in parts) < 2: fails.append("fewer than 2 of 3 periods positive")
    if whole["net"] <= 0: fails.append("overall result not positive")
    if whole["pf"] < MIN_PF: fails.append(f"profit factor {whole['pf']:.2f} is under {MIN_PF}")
    if whole["dd"] > MAX_DD: fails.append(f"worst fall {whole['dd']:.1%} is over 8%")
    detail = show(whole) + "; periods " + " / ".join(f"{p['net']:+.2%} ({p['n']})" for p in parts)
    if st["would_stop"]: detail += f"; the 5% STOP would have fired on {st['would_stop'][:10]}"
    log_trial(sid, "research_backtest", not fails, detail + ("; " + "; ".join(fails) if fails else ""))
    return not fails, detail, fails, whole


def buried(sid):
    """First failure on record, if any. A failed idea never reaches the hidden data."""
    f = ROOT / "reports/trials.csv"
    past = [r for r in csv.DictReader(f.open()) if r["idea"] == sid] if f.exists() else []
    failed = [r["stage"] for r in past if r["result"] == "FAIL"]
    missing = [x for x in ("napkin", "twins") if not any(r["stage"] == x for r in past)]
    return f"failed {failed[0]}" if failed else f"has not taken: {missing}" if missing else ""


def final(sid):
    why = buried(sid)
    if why:
        raise SystemExit(f"{sid} {why}. The hidden data stays closed.")
    ok, _, fails, whole = research(sid)
    if not ok:
        raise SystemExit(f"{sid} has not passed research: {fails}. The hidden data stays closed.")
    if LEDGER.exists() and any(r["idea"] == sid for r in csv.DictReader(LEDGER.open())):
        raise SystemExit(f"{sid} has already had its one look at the hidden data.")
    if sid not in strategies.locks():
        raise SystemExit(f"{sid} is not locked.")
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:           # written BEFORE looking
        w = csv.writer(f)
        if new: w.writerow(["idea", "opened_utc", "rules_fingerprint"])
        w.writerow([sid, f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}", strategies.fingerprint(sid)])
    cut = market.split_date()
    end = pd.Timestamp("2026-12-31", tz="UTC")
    st = run(sid, cut, end, "hidden_exam")
    s = stats(st["trades"], st)
    late = stats(run(sid, cut, end, "hidden_exam", delay=1)["trades"])
    best3 = stats(sorted(st["trades"], key=lambda t: -t["pnl"])[3:])
    fails = []
    if s["n"] < MIN_HIDDEN: fails.append(f"only {s['n']} hidden trades, need {MIN_HIDDEN}")
    if s["n"] + whole["n"] < MIN_TRADES: fails.append(f"only {s['n'] + whole['n']} trades in total, need {MIN_TRADES}")
    if s["net"] <= 0: fails.append("hidden result not positive")
    if s["pf"] < MIN_PF: fails.append(f"hidden profit factor {s['pf']:.2f} is under {MIN_PF}")
    if s["dd"] > MAX_DD: fails.append(f"hidden worst fall {s['dd']:.1%} is over 8%")
    if late["net"] <= 0: fails.append(f"loses when entered one candle late ({late['net']:+.2%})")
    if best3["net"] <= 0: fails.append(f"loses without its 3 best trades ({best3['net']:+.2%})")
    detail = f"{show(s)}; one candle late {late['net']:+.2%}; without best 3 {best3['net']:+.2%}"
    log_trial(sid, "hidden_exam", not fails, detail + ("; " + "; ".join(fails) if fails else ""))
    if not fails:
        w_path = ROOT / "reports/winners.csv"
        new = not w_path.exists()
        with w_path.open("a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(["idea", "rules_fingerprint", "research", "hidden", "approved_by_you"])
            w.writerow([sid, strategies.fingerprint(sid), show(whole), detail, "no"])
    return not fails, detail, fails


if __name__ == "__main__":
    args = sys.argv[1:]
    for sid in [a for a in args if a != "--final"]:
        r = final(sid) if "--final" in args else research(sid)
        print("PASS" if r[0] else "FAIL", sid, "|", r[1], "|", "; ".join(r[2]))
