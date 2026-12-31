"""Helpers shared by every strategy. Everything here looks backwards only.

A signal is True on a candle that has CLOSED with the trigger. The entry is the next candle's open.
"""
import numpy as np
import pandas as pd

STOP_WIDTH = 2.0            # stop = 2 x the normal move over the holding time. Same for all ideas, not tunable.
STOP_MIN, STOP_MAX = 0.02, 0.25


def daily(df):
    """Completed UTC days only."""
    g = df.resample("1D")
    d = pd.DataFrame({"open": g.open.first(), "high": g.high.max(), "low": g.low.min(),
                      "close": g.close.last(), "volume": g.volume.sum(), "n": g.close.count()})
    return d[d.n == 24]


def on_day_close(day_signal, df):
    """Place a daily signal on the 23:00 candle, the one that closes the day."""
    s = pd.Series(False, index=df.index)
    t = day_signal.index[day_signal.fillna(False).astype(bool)] + pd.Timedelta(hours=23)
    s[t.intersection(s.index)] = True
    return s


def stop_fraction(df, hold_h):
    """Distance to the stop as a fraction of price, from the last 30 days of hourly moves."""
    vol = np.log(df.close).diff().rolling(720, min_periods=360).std()
    return (STOP_WIDTH * vol * np.sqrt(hold_h)).clip(STOP_MIN, STOP_MAX)
