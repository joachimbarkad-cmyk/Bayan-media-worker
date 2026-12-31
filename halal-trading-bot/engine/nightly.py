"""Night shift: bring the paper account up to date and write reports/brief.md. Run: python -m engine.nightly"""
import pandas as pd

import strategies
from data import market
from engine import paper_engine as pe
from halal.halal_gate import COINS
from ideas import publish
from strategies.common import daily


def pct(x):
    return f"{x:+.1%}"


def market_table():
    rows = []
    for c in COINS:
        d = daily(market.load(c, "paper"))
        p = d.close
        rows.append((c, p.iloc[-1], p.iloc[-1] / p.iloc[-2] - 1, p.iloc[-1] / p.iloc[-31] - 1, p.iloc[-1] / p.iloc[-51:-1].max() - 1))
    return d.index[-1], rows


def main():
    if pe.STOP.exists():
        print("STOP.flag exists: exits are still processed, no new entries.")
    before = pe.load_state()
    done = {t["id"] for t in before["trades"]}, {t["id"] for t in before["skipped"]}
    pe.catchup()
    publish.main()
    st = pe.load_state()
    approved, watched = pe.roster()
    day, rows = market_table()
    new = [t for t in st["trades"] if t["id"] not in done[0]]
    seen = [t for t in st["skipped"] if t["id"] not in done[1]]
    choices = []
    for r in publish.rows("reports/winners.csv"):
        if r["idea"] not in approved:
            choices.append(f"`{r['idea']}` passed every gate. To let it trade pretend money, change `approved_by_you` to `yes` in `reports/winners.csv`.")
    if pe.STOP.exists():
        choices.append("STOP.flag is on. Read why, then delete the file yourself if you want new entries again.")
    choices += [f"`{k}` was paused: {v}. Leave it paused, or retire it." for k, v in st["paused"].items()]
    L = [f"# Morning brief, prices to {day:%Y-%m-%d} (UTC)", "",
         f"**Paper account: ${st['equity']:,.2f}** (started at ${pe.sim.CONFIG['start_balance']:,}, worst fall {st['max_dd']:.2%}). No real money anywhere.", "",
         f"- Approved to paper trade: {', '.join(sorted(approved)) or 'none'}",
         f"- Watched with imaginary trades: {', '.join(sorted(watched)) or 'none'}",
         f"- Paper trades closed since last brief: {len(new)}. Imaginary trades finished: {len(seen)}.",
         f"- Open now: {len(st['positions'])} paper, {len(st['imaginary'])} imaginary."]
    L += [f"  - {'paper' if t in new else 'imaginary'} {t['strategy']} {t['coin']}: {t['ret']:+.2%} after costs ({t['why']})" for t in new + seen]
    im = [t["ret"] for t in st["skipped"] if t["strategy"] in watched]
    if im:
        L.append(f"- Imaginary record so far: {len(im)} trades, average {sum(im) / len(im):+.2%} after costs.")
    L += ["", "## Decisions for you", ""] + ([f"{i}. {c}" for i, c in enumerate(choices[:3], 1)] or ["None today."])
    L += ["", "## Market", "", "| Coin | Price | 1 day | 30 days | From 50-day high |", "|---|---|---|---|---|"]
    L += [f"| {c} | {p:,.4g} | {pct(a)} | {pct(b)} | {pct(h)} |" if p < 1000 else f"| {c} | {p:,.0f} | {pct(a)} | {pct(b)} | {pct(h)} |" for c, p, a, b, h in rows]
    L += ["", "Prices: Binance public archive. Not financial advice, and not a fatwa."]
    (pe.REPORTS / "brief.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
