"""Halal gate: plain code, no AI. Runs before scoring an idea and before every paper order.

It enforces rules; it does not issue rulings. Scholars disagree about crypto itself (see halal/RULINGS.md).
"""
import json
from pathlib import Path

RULES = json.loads((Path(__file__).parent / "rules.json").read_text())
COINS = list(RULES["allowed_coins"])


def check_idea(card):
    """Return a list of reasons to refuse an idea card. Empty list = may continue."""
    bad = []
    if card.get("instrument") not in RULES["allowed_instruments"]:
        bad.append(f"instrument '{card.get('instrument')}' is not spot")
    if card.get("side") not in RULES["allowed_sides"]:
        bad.append(f"side '{card.get('side')}' means selling something you do not own")
    for f in card.get("features", []):
        if f in RULES["forbidden_features"]:
            bad.append(f"uses {f}")
    for c in card.get("coins", []):
        if c not in RULES["allowed_coins"]:
            bad.append(f"{c} is not on the allowed coin list")
    return bad


def check_buy(coin, notional, cash, instrument="spot", leverage=1):
    """Return '' if a buy is allowed, else the reason it is refused."""
    if instrument not in RULES["allowed_instruments"]:
        return f"halal: {instrument} is not spot"
    if leverage != 1:
        return "halal: leverage means borrowed money"
    if coin not in RULES["allowed_coins"]:
        return f"halal: {coin} is not on the allowed coin list"
    if notional <= 0:
        return "halal: not a real purchase"
    if notional > cash + 1e-9:
        return "halal: not enough settled cash, and borrowing is forbidden"
    return ""


def check_sell(qty, owned_qty):
    """You may only sell what you already own and have received."""
    if qty <= 0 or qty > owned_qty * (1 + 1e-12):
        return "halal: cannot sell more than you own"
    return ""
