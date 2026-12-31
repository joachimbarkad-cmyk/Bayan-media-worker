"""Rebuilds inbox.md, survivors.md and graveyard.md from the cards, scores.csv and trials.csv, so they cannot drift apart.
Run: python -m ideas.publish"""
import csv
from pathlib import Path

import strategies
from halal.halal_gate import check_idea

HERE = Path(__file__).parent
CUTOFF = 9
ALREADY_REFUSED = [   # blueprint ideas that never reach scoring
    (dict(id="funding_carry", instrument="perpetual", side="short", features=["funding_income"], coins=["BTC"]), "Hold spot, short the perpetual, collect funding"),
    (dict(id="unlock_short", instrument="perpetual", side="short", features=["short"], coins=["AVAX"]), "Short a coin before new supply unlocks"),
    (dict(id="leveraged_rebound", instrument="futures", side="buy", features=["leverage"], coins=["BTC"]), "Buy liquidation crashes with borrowed money"),
    (dict(id="idle_cash_yield", instrument="lending", side="buy", features=["stablecoin_yield", "lending"], coins=[]), "Earn yield on idle stablecoins"),
]
MISSING = ["Token unlocks: no verified calendar with the date each unlock became public. Marked missing, not guessed.",
           "Index rebalances: no verified calendar. Marked missing, not guessed.",
           "Liquidation totals: no free full history. `flush_rebound` uses heavy-volume drops as a stand-in."]


def rows(name):
    f = HERE.parent / name
    return list(csv.DictReader(f.open())) if f.exists() else []


def main():
    scores, trials = {}, {}
    for r in rows("ideas/scores.csv"):
        scores.setdefault(r["idea"], {})[r["scorer"]] = r
    for r in rows("reports/trials.csv"):
        trials.setdefault(r["idea"], []).append(r)
    inbox, alive, dead = [], [], []
    for sid in strategies.all_ids():
        c, s = strategies.get(sid).CARD, scores.get(sid, {})
        low = min((int(r["total"]) for r in s.values()), default=None)
        card = (f"## {sid}\n- **Behaviour:** {c['behavior']}\n- **Why it repeats:** {c['why']}\n- **Trigger:** {c['trigger']}\n"
                f"- **Holds for:** {c['hold_h']} hours\n- **Proved wrong if:** {c['wrong_if']}\n- **Source:** {c['source']}\n")
        if s:
            card += "- **Score:** " + ", ".join(f"{k} {r['total']}/12" for k, r in s.items()) + f" -> {low}\n"
        fails = [t for t in trials.get(sid, []) if t["result"] == "FAIL"]
        if len(s) < 2:
            inbox.append(card)
        elif low < CUTOFF:
            worst = min(s.values(), key=lambda r: int(r["total"]))
            dead.append(card + f"- **Died at:** scoring, {low}/12. {worst['reason_for_cause']}.\n")
        elif fails:
            dead.append(card + f"- **Died at:** {fails[0]['stage']} ({fails[0]['utc_time'][:10]})\n" +
                        "".join(f"- **{t['stage']} {t['result']}:** {t['detail']}\n" for t in trials[sid]))
        else:
            alive.append(card + "".join(f"- **{t['stage']}:** {t['detail']}\n" for t in trials.get(sid, [])))
    halal = "".join(f"- **{c['id']}** ({text}): {'; '.join(check_idea(c))}\n" for c, text in ALREADY_REFUSED)
    (HERE / "inbox.md").write_text("# Inbox: ideas waiting for both scores\n\n" + ("\n".join(inbox) or "Empty.\n"))
    (HERE / "survivors.md").write_text("# Survivors: passed everything so far\n\n" + ("\n".join(alive) or "None.\n"))
    (HERE / "graveyard.md").write_text(
        "# Graveyard\n\nA dead idea never comes back under a new name or with new settings.\n\n# Refused by the halal gate, never tested\n\n" + halal +
        "\n# Could not be tested\n\n" + "".join(f"- {m}\n" for m in MISSING) + "\n# Scored or tested, and buried\n\n" + "\n".join(dead))
    print(f"inbox {len(inbox)}, survivors {len(alive)}, buried {len(dead)}")


if __name__ == "__main__":
    main()
