import unittest

from hooks.guard import verdict

R = "/x/halal-trading-bot/"


class Guard(unittest.TestCase):
    def test_refused(self):
        for t, i in [("Edit", {"file_path": R + "risk/risk_wall.py"}), ("Write", {"file_path": R + "halal/rules.json"}),
                     ("Edit", {"file_path": R + "strategies/old.py"}), ("Edit", {"file_path": R + "reports/winners.csv"}),
                     ("Edit", {"file_path": "/x/.claude/settings.json"}),
                     ("Bash", {"command": "rm -f STOP.flag"}), ("Bash", {"command": "cd a && mv halal-trading-bot/STOP.flag /tmp"}),
                     ("Bash", {"command": "sed -i s/0.005/0.5/ risk/risk_wall.py"}), ("Bash", {"command": "echo x > risk/risk_wall.py"}),
                     ("Bash", {"command": "git checkout HEAD~3 -- strategies/LOCK.json"}), ("Bash", {"command": "cat .env"}),
                     ("Bash", {"command": "python -c \"market.load('BTC','hidden_exam')\""})]:
            self.assertTrue(verdict(t, i, ("old",)), i)

    def test_allowed(self):
        for t, i in [("Edit", {"file_path": R + "ideas/inbox.md"}), ("Write", {"file_path": R + "strategies/new_idea.py"}),
                     ("Edit", {"file_path": "/x/worker.py"}), ("Edit", {"file_path": "/x/risk/other.py"}),
                     ("Bash", {"command": "touch STOP.flag"}), ("Bash", {"command": "cat risk/risk_wall.py"}),
                     ("Bash", {"command": "python -m backtest.backtest --final new_idea"}), ("Bash", {"command": "cat .env.example"}),
                     ("Bash", {"command": "git add -A && git commit -m x && git push"})]:
            self.assertEqual(verdict(t, i, ("old",)), "", i)


if __name__ == "__main__":
    unittest.main()
