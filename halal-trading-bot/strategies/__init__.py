"""Loads strategies and refuses any whose rules changed after they were locked."""
import hashlib
import importlib
import json
from pathlib import Path

from halal.halal_gate import COINS

HERE = Path(__file__).parent
LOCK = HERE / "LOCK.json"


def fingerprint(sid):
    """Covers the strategy and the shared stop rule."""
    return hashlib.sha256((HERE / f"{sid}.py").read_bytes() + (HERE / "common.py").read_bytes()).hexdigest()


def locks():
    return json.loads(LOCK.read_text()) if LOCK.exists() else {}


def all_ids():
    return sorted(p.stem for p in HERE.glob("*.py") if p.stem not in ("__init__", "common"))


def get(sid):
    m = importlib.import_module(f"strategies.{sid}")
    want = locks().get(sid)
    if want and want != fingerprint(sid):
        raise RuntimeError(f"{sid}: rules changed after locking. A changed idea is a new idea and needs a new card.")
    if len(m.CARD["params"]) > 3:
        raise RuntimeError(f"{sid}: more than 3 adjustable settings")
    c = m.CARD["coins"]
    m.COINS = COINS if c == "ALL" else [x for x in COINS if x != "BTC"] if c == "ALTS" else c
    return m


def lock(sid):
    l = locks()
    if sid in l:
        raise RuntimeError(f"{sid} is already locked")
    l[sid] = fingerprint(sid)
    LOCK.write_text(json.dumps(l, indent=1, sort_keys=True))
