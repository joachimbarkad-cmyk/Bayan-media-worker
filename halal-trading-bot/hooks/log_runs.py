"""PostToolUse hook: keeps a line for every test or engine command Claude runs."""
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

e = json.load(sys.stdin)
cmd = e.get("tool_input", {}).get("command", "")
if re.search(r"backtest\.(lab|backtest)|paper_engine", cmd):
    with (Path(__file__).parents[1] / "reports/tool_log.csv").open("a", newline="") as f:
        csv.writer(f).writerow([f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}", " ".join(cmd.split())[:300]])
