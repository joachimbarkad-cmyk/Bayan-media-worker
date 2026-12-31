"""Red-team audit on research data only. It never changes a verdict.

  python -m backtest.audit fetch [part/of]   download coins that faded or were delisted (research only, never traded)
  python -m backtest.audit run <id>          does the idea survive on coins nobody would pick today?
"""
import sys

import numpy as np
import pandas as pd

import strategies
from backtest.lab import clear_of, log_trial, trade
from data import market
from engine.sim import cost
from strategies.common import stop_fraction

# Larger payment/infrastructure coins on Binance by early 2021 that are NOT on the allowed list. Many sank or were delisted.
FADED = ["EOS", "NEO", "IOTA", "QTUM", "ICX", "ONT", "WAVES", "XMR", "DASH", "ZEC", "ETC", "XTZ", "ALGO", "EGLD", "KSM",
         "HBAR", "NANO", "OMG", "ZIL", "IOST", "VET", "TRX", "XEM", "FTM", "NEAR", "LSK", "DCR", "BTG"]


def measure(sid, coins):
    m, btc, rows = strategies.get(sid), market.load("BTC"), []
    hold = m.CARD["hold_h"]
    for c in coins:
        df = market.load(c)
        sig = np.flatnonzero(np.asarray(m.signal(df, btc)).astype(bool) & (df.volume.to_numpy() > 0))
        stop, nxt = stop_fraction(df, hold).to_numpy(), 0
        for i in sig:
            if i >= nxt and not np.isnan(stop[i]):
                nxt = i + hold
                r = trade(df, stop, i, hold, cost(c))
                if r is not None:
                    rows.append((c, df.index[i], r))
    return pd.DataFrame(rows, columns=["coin", "time", "ret"])


def line(d, hold):
    block = d.time.dt.as_unit("s").astype("int64") // (3600 * max(hold, 24))
    b = d.ret.groupby(block.values).mean()
    top = d.ret.sort_values().iloc[:-max(1, len(d) // 20)].mean()
    return (f"{len(d)} trades, average {d.ret.mean():+.2%}, median {d.ret.median():+.2%}, winners {(d.ret > 0).mean():.0%}, "
            f"average without the best 5% of trades {top:+.2%}, t={b.mean() / (b.std() / np.sqrt(len(b))):.1f} over {len(b)} periods")


def run(sid):
    m = strategies.get(sid); hold = m.CARD["hold_h"]
    a, b = measure(sid, m.COINS), measure(sid, FADED)
    print("allowed coins:", line(a, hold)); print("faded coins  :", line(b, hold))
    for name, d in (("allowed", a), ("faded", b)):
        print(name, "by year:", ", ".join(f"{y} {g.ret.mean():+.1%} ({len(g)})" for y, g in d.groupby(d.time.dt.year)))
    ok = b.ret.mean() > 0
    log_trial(sid, "faded_coin_audit", ok, "allowed: " + line(a, hold) + " | faded: " + line(b, hold))
    print("PASS" if ok else "FAIL")


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        k, n = map(int, (sys.argv[2] if len(sys.argv) > 2 else "0/1").split("/"))
        for c in FADED[k::n]:
            d = market.update(c); print(c, d.index[0].date(), d.index[-1].date(), flush=True)
    else:
        run(sys.argv[2])
