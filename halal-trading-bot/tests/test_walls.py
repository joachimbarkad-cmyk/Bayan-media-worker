"""Shows each limit refusing an order. Run: python -m unittest -v"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from data import market
from engine import paper_engine as pe
from engine import sim
from halal import halal_gate as hg
from risk import risk_wall as rw

T0 = pd.Timestamp("2027-01-04", tz="UTC")     # a Monday


def order(**k):
    return {**dict(coin="BTC", strategy="a", family="f", entry=100.0, stop=90.0, cost=0.002, risk_frac=0.005, spread=None, median_spread=None), **k}


def acct(**k):
    return {**dict(equity=10000.0, cash=10000.0, day_start=10000.0, week_start=10000.0, day_low=10000.0, week_low=10000.0, positions=[], stop_flag=False), **k}


def pos(coin, family, risk):
    return dict(coin=coin, family=family, strategy="x", risk=risk)


class HalalGate(unittest.TestCase):
    card = dict(instrument="spot", side="buy", features=[], coins=["BTC"])

    def test_clean_idea_passes(self): self.assertEqual(hg.check_idea(self.card), [])
    def test_perpetual_refused(self): self.assertTrue(hg.check_idea({**self.card, "instrument": "perpetual"}))
    def test_short_refused(self): self.assertTrue(hg.check_idea({**self.card, "side": "short"}))
    def test_each_forbidden_feature_refused(self):
        for f in hg.RULES["forbidden_features"]:
            self.assertTrue(hg.check_idea({**self.card, "features": [f]}), f)
    def test_lending_and_perp_coins_refused(self):
        for c in ("AAVE", "COMP", "SNX", "DOGE"):
            self.assertTrue(hg.check_idea({**self.card, "coins": [c]}), c)
    def test_borrowing_refused(self): self.assertIn("borrowing", hg.check_buy("BTC", 101, 100))
    def test_leverage_refused(self): self.assertIn("leverage", hg.check_buy("BTC", 10, 100, leverage=2))
    def test_cannot_sell_more_than_owned(self):
        self.assertTrue(hg.check_sell(2, 1)); self.assertEqual(hg.check_sell(1, 1), "")


class RiskWall(unittest.TestCase):
    def refused(self, o, a, words):
        q, why = rw.check_entry(o, a); self.assertEqual(q, 0); self.assertIn(words, why)

    def test_size_loses_half_percent_at_the_stop(self):
        q, why = rw.check_entry(order(), acct())
        self.assertEqual(why, "ok"); self.assertAlmostEqual(q * (100 * 1.002 - 90 * 0.998), 50)
    def test_bigger_request_is_cut_down(self):
        self.assertEqual(rw.check_entry(order(risk_frac=0.5), acct()), rw.check_entry(order(), acct()))
    def test_never_spends_more_than_cash(self):
        q, _ = rw.check_entry(order(stop=99.9), acct(cash=1000)); self.assertLessEqual(q * 100 * 1.002, 1000 + 1e-6)
    def test_two_strategies_same_behaviour_share_one_limit(self):
        self.refused(order(strategy="b"), acct(positions=[pos("ETH", "f", 50)]), "family limit")
    def test_total_limit(self):
        self.refused(order(), acct(positions=[pos("ETH", "g", 50), pos("SOL", "h", 50), pos("ADA", "i", 50)]), "total limit")
    def test_four_trades(self):
        self.refused(order(), acct(positions=[pos(c, c, 1) for c in "abcd"]), "4 open")
    def test_daily_lock(self): self.refused(order(), acct(equity=9900), "daily lock")
    def test_bounce_does_not_unlock_the_day(self): self.refused(order(), acct(equity=9950, day_low=9880), "daily lock")
    def test_weekly_lock(self): self.refused(order(), acct(equity=9750, day_start=9760), "weekly lock")
    def test_wide_spread(self): self.refused(order(spread=0.0031, median_spread=0.001), acct(), "spread")
    def test_stop_flag(self): self.refused(order(), acct(stop_flag=True), "STOP.flag")
    def test_bad_stop(self): self.refused(order(stop=101), acct(), "stop")
    def test_drawdown_line(self): self.assertTrue(rw.drawdown_hit(9500, 10000)); self.assertFalse(rw.drawdown_hit(9501, 10000))


def sig(**k):
    return {**dict(strategy="a", family="f", coin="BTC", signal_time=T0 - pe.HOUR, stop_frac=0.1, hold_h=2), **k}


class Simulator(unittest.TestCase):
    def test_timed_exit_and_costs(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig()])
        sim.close_hour(st, T0, {"BTC": (100, 95, 101)})
        sim.close_hour(st, T0 + pe.HOUR, {"BTC": (101, 100, 110)})
        sim.open_hour(st, T0 + 2 * pe.HOUR, {"BTC": 110.0}, [])
        t, c = st["trades"][0], sim.cost("BTC")
        self.assertEqual(t["why"], "time"); self.assertAlmostEqual(t["ret"], 110 * (1 - c) / (100 * (1 + c)) - 1)
        self.assertAlmostEqual(st["cash"], 10000 + t["pnl"]); self.assertEqual(st["positions"], [])
    def test_gap_through_stop_fills_at_worse_price(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig()])
        sim.close_hour(st, T0, {"BTC": (80, 70, 75)})
        self.assertEqual(st["trades"][0]["exit"], 80)
    def test_duplicate_signal_ignored(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig(), sig()]); sim.open_hour(st, T0, {"BTC": 100.0}, [sig()])
        self.assertEqual(len(st["positions"]), 1); self.assertEqual(st["imaginary"], [])
    def test_stop_flag_blocks_entry_but_not_exit(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig()])
        sim.open_hour(st, T0 + 2 * pe.HOUR, {"BTC": 120.0, "ETH": 10.0}, [sig(coin="ETH", family="g")], stop_flag=True)
        self.assertEqual((len(st["positions"]), len(st["trades"])), (0, 1)); self.assertIn("STOP", st["imaginary"][0]["skip_reason"])
    def test_skipped_trade_never_touches_balance(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig()], blocked=lambda s: "test")
        sim.close_hour(st, T0, {"BTC": (100, 1, 1)})
        self.assertEqual(st["equity"], 10000); self.assertLess(st["skipped"][0]["ret"], -0.09)


class DrawdownStop(unittest.TestCase):
    def test_breach_at_the_close_is_remembered(self):
        st, fired = sim.new_state(10000.0), []
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig(stop_frac=0.02, hold_h=9)])
        st["stop_peak"] = st["equity"] / 0.949
        sim.close_hour(st, T0, {"BTC": (100, 99, 100)})
        sim.open_hour(st, T0 + pe.HOUR, {"BTC": 101.0, "ETH": 10.0}, [sig(coin="ETH", family="g")], on_stop=lambda: fired.append(1))
        self.assertEqual(fired, [1]); self.assertIn("STOP", st["imaginary"][0]["skip_reason"])
    def test_overselling_raises(self):
        st = sim.new_state(10000.0)
        sim.open_hour(st, T0, {"BTC": 100.0}, [sig()]); st["owned"]["BTC"] /= 2
        with self.assertRaises(RuntimeError): sim.open_hour(st, T0 + 2 * pe.HOUR, {"BTC": 100.0}, [])


class Engine(unittest.TestCase):
    """Restart, stale price, duplicate and STOP.flag drills, on invented prices with a fake clock."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); home = Path(self.tmp.name); (home / "reports").mkdir()
        idx = pd.date_range(T0 - pd.Timedelta(days=60), T0 + pd.Timedelta(hours=5), freq="h")
        self.full = pd.DataFrame(dict(open=100.0, high=101.0, low=99.0, close=100.0, volume=1e6), index=idx)
        self.clock = T0 + pd.Timedelta(seconds=6); self.age = 1; self.quote_calls = 0
        def signals(t, candles, ids): return [sig(signal_time=t - pe.HOUR, hold_h=1)]
        for p in (mock.patch.multiple(pe, REPORTS=home / "reports", STATE=home / "reports/s.json", STOP=home / "STOP.flag", COINS=["BTC"],
                                      signals_at=signals, roster=lambda: ({"a"}, set())),
                  mock.patch.object(market, "live_candles", lambda c: self.full[self.full.index <= self.clock.floor("h")]),
                  mock.patch.object(market, "live_quote", lambda c: (99.99, 100.01, self.clock - pd.Timedelta(seconds=self.age))),
                  mock.patch.object(market, "CACHE", home)):
            p.start(); self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        st = {**sim.new_state(10000.0), "started": str(T0), "next_open": str(T0), "next_close": str(T0), "paused": {}, "spreads": {}}
        pe.save(st)

    def tick(self):                                     # every call starts from disk, i.e. a restart
        st = pe.load_state(); pe.tick(st, lambda: self.clock); return pe.load_state()

    def test_restart_does_not_duplicate(self):
        self.tick(); st = self.tick()
        self.assertEqual(len(st["positions"]), 1); self.assertEqual(st["imaginary"], [])
    def test_stale_price_pauses_entry(self):
        self.age = 61; st = self.tick()
        self.assertEqual(st["positions"], []); self.assertIn("60 seconds", st["imaginary"][0]["skip_reason"])
    def test_missed_hours_are_expired_not_backdated(self):
        self.clock = T0 + pd.Timedelta(hours=3, seconds=6); st = self.tick()
        self.assertEqual(len(st["positions"]), 1); self.assertEqual(len(st["skipped"]), 3)
        self.assertTrue(all("offline" in s["skip_reason"] for s in st["skipped"]))
    def test_stop_flag_blocks_entries(self):
        pe.STOP.write_text("x"); st = self.tick()
        self.assertEqual(st["positions"], []); self.assertIn("STOP", st["imaginary"][0]["skip_reason"])
    def test_crash_while_saving_keeps_old_state(self):
        before = pe.STATE.read_text()
        with mock.patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
            pe.save({**json.loads(before), "cash": 1})
        self.assertEqual(pe.STATE.read_text(), before)
    def test_fading_strategy_is_paused(self):
        st = pe.load_state(); st["trades"] = [dict(id=str(i), strategy="a", moved_as_predicted=False, ret=-0.01) for i in range(20)]
        pe.review(st); self.assertIn("a", st["paused"])


class NoFutureData(unittest.TestCase):
    """Cut history short; every past signal and stop must stay identical."""
    @unittest.skipUnless((market.CACHE / "BTC.pkl").exists(), "download data first")
    def test_signals_do_not_change_when_the_future_is_removed(self):
        import strategies
        from strategies.common import stop_fraction
        btc, cut = market.load("BTC"), 30000
        for sid in strategies.all_ids():
            m = strategies.get(sid); c = m.COINS[min(1, len(m.COINS) - 1)]
            df = market.load(c); short = df.iloc[:cut + 13]; b = btc[btc.index <= short.index[-1]]
            full, part = np.asarray(m.signal(df, btc))[:len(short)], np.asarray(m.signal(short, b))
            self.assertTrue((full == part).all(), sid)
            a, z = stop_fraction(df, 24)[:len(short)], stop_fraction(short, 24)
            self.assertTrue(np.allclose(a, z, equal_nan=True), sid)


if __name__ == "__main__":
    unittest.main()
