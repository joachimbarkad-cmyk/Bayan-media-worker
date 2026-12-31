"""Market data. Public prices only: no account, no key, no order endpoint exists in this file.

History : Binance's official public archive (checksums verified).
Live    : Binance's public market-data endpoint, used only by the always-on engine.
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).parent
CACHE = HERE / "cache"
ARCHIVE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
LIVE = "https://data-api.binance.vision/api/v3"
SPLIT = HERE / "split.json"
H = pd.Timedelta(hours=1)
COLS = ["open", "high", "low", "close", "volume"]   # volume is in dollars (USDT)
RENAMED = {"POL": ["MATICUSDT", "POLUSDT"]}          # MATIC became POL one-for-one in Sept 2024


def _get(url, **kw):
    for i in range(4):
        try:
            r = requests.get(url, timeout=60, **kw)
            if r.status_code in (200, 404):
                return r
        except requests.RequestException:
            if i == 3:
                raise
    r.raise_for_status()
    return r


def _keys(prefix):
    return re.findall(r"<Key>([^<]+\.zip)</Key>", _get(ARCHIVE, params={"prefix": prefix}).text)


def _parse(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    a = pd.read_csv(z.open(z.namelist()[0]), header=None)
    a = a[pd.to_numeric(a[0], errors="coerce").notna()].astype(float)
    ms = np.where(a[0] > 1e14, a[0] / 1000, a[0])     # archive switched to microseconds in 2025
    out = a[[1, 2, 3, 4, 7]].copy()
    out.columns = COLS
    out.index = pd.to_datetime(ms.astype("int64"), unit="ms", utc=True).floor("h")
    return out


def _download(key):
    raw = _get(f"{ARCHIVE}/{key}").content
    want = _get(f"{ARCHIVE}/{key}.CHECKSUM").text.split()
    if want and hashlib.sha256(raw).hexdigest() != want[0]:
        raise RuntimeError(f"checksum mismatch: {key}")
    return _parse(raw)


def update(coin):
    """Download whatever the archive has that we do not, and store it."""
    CACHE.mkdir(exist_ok=True)
    f = CACHE / f"{coin}.pkl"
    old = pd.read_pickle(f) if f.exists() else None
    last = old.index[-1] if old is not None else pd.Timestamp("2000-01-01", tz="UTC")
    want = []
    for sym in RENAMED.get(coin, [coin + "USDT"]):
        months = _keys(f"data/spot/monthly/klines/{sym}/1h/")
        want += [k for k in months if k[-11:-4] >= f"{last:%Y-%m}"]
        done = max((k[-11:-4] for k in months), default="0000-00")
        now = dt.datetime.now(dt.timezone.utc)
        for m in {f"{now:%Y-%m}", f"{now.replace(day=1) - dt.timedelta(days=1):%Y-%m}"}:
            if m > done:
                want += [k for k in _keys(f"data/spot/daily/klines/{sym}/1h/{sym}-1h-{m}")
                         if k[-14:-4] >= f"{last:%Y-%m-%d}"]
    with cf.ThreadPoolExecutor(12) as ex:
        parts = ([old] if old is not None else []) + list(ex.map(_download, sorted(want)))
    d = pd.concat(parts)
    d = d[~d.index.duplicated(keep="last")].sort_index()
    grid = pd.date_range(d.index[0], d.index[-1], freq="h")
    d = d.reindex(grid)                                # exchange outages: flat price, zero volume
    d["volume"] = d["volume"].fillna(0)
    d["close"] = d["close"].ffill()
    for c in ("open", "high", "low"):
        d[c] = d[c].fillna(d["close"])
    d.to_pickle(f)
    return d


def split_date():
    return pd.Timestamp(json.loads(SPLIT.read_text())["hidden_from"])


def load(coin, part="research"):
    """part='research' returns only the first 75%. 'hidden_exam' and 'paper' are for
    backtest.py --final and the paper engine; the Claude hook blocks other uses."""
    d = pd.read_pickle(CACHE / f"{coin}.pkl")
    if part == "research":
        return d[d.index < split_date()]
    if part in ("hidden_exam", "paper"):
        return d
    raise ValueError(part)


def live_candles(coin, limit=1000, base=LIVE):
    """Recent hourly candles including the one still forming (last row)."""
    r = requests.get(f"{base}/klines", params={"symbol": coin + "USDT", "interval": "1h", "limit": limit}, timeout=15)
    r.raise_for_status()
    a = pd.DataFrame(r.json())
    out = a[[1, 2, 3, 4, 7]].astype(float)
    out.columns = COLS
    out.index = pd.to_datetime(a[0].astype("int64"), unit="ms", utc=True)
    return out


def live_quote(coin, base=LIVE):
    """Bid, ask and the time of the last real trade."""
    q = requests.get(f"{base}/ticker/bookTicker", params={"symbol": coin + "USDT"}, timeout=15)
    t = requests.get(f"{base}/trades", params={"symbol": coin + "USDT", "limit": 1}, timeout=15)
    q.raise_for_status(), t.raise_for_status()
    q = q.json()
    return float(q["bidPrice"]), float(q["askPrice"]), pd.Timestamp(t.json()[-1]["time"], unit="ms", tz="UTC")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(HERE.parent))
    from halal.halal_gate import COINS
    first, end = [], []
    for c in COINS:
        d = update(c)
        first.append(d.index[0]); end.append(d.index[-1])
        print(f"{c:5} {d.index[0]:%Y-%m-%d} -> {d.index[-1]:%Y-%m-%d %H:%M}  {len(d)} hours, {int((d.volume == 0).sum())} missing")
    if not SPLIT.exists():                              # chosen once, never moved
        a, b = min(first), max(end)
        cut = (a + (b - a) * 0.75).floor("D")
        SPLIT.write_text(json.dumps({"hidden_from": f"{cut:%Y-%m-%dT00:00:00+00:00}", "history_from": f"{a:%Y-%m-%d}",
                                     "history_to": f"{b:%Y-%m-%d}", "rule": "latest 25% of history is hidden"}, indent=1))
    print(SPLIT.read_text())
