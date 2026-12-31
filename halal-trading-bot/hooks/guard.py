"""PreToolUse hook: stops Claude from touching the walls. Exit code 2 = refused.

This is a guard rail against mistakes, not a vault: a determined program could get round it.
The real protections are that no order-placing code exists and that you hold no exchange key here.
Only a person changes these files (for example on github.com).
"""
import json
import re
import sys

BOT = "halal-trading-bot/"
PROTECTED = [r"risk/", r"halal/(rules\.json|halal_gate\.py)", r"hooks/", r"STOP\.flag", r"config\.json", r"data/split\.json",
             r"strategies/(LOCK\.json|common\.py)", r"reports/(holdout_ledger|winners|trials)\.csv", r"reports/paper_state\.json"]
PATH = re.compile("(" + "|".join(PROTECTED) + ")")
WRITES = re.compile(r"(\brm\b|\bmv\b|\bcp\b|\bsed\b[^|;&]*\s-i|\btee\b|\btruncate\b|\bunlink\b|\bdd\b|\bchmod\b|\bpatch\b|\bln\b|"
                    r"-delete\b|write_text|\.write\(|os\.remove|\.unlink|open\([^)]*['\"][wa]|"
                    r"git\s+(checkout|restore|rm|mv|clean|reset|stash|apply)\b)")
HIDDEN = re.compile(r"(hidden_exam|cache/\w*\*?\.pkl|part\s*=\s*['\"]paper)")


def verdict(tool, inp, locked=()):
    if tool in ("Edit", "Write", "NotebookEdit"):
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        if re.search(r"(^|/)\.env$", path):
            return "secrets file"
        if path.endswith(".claude/settings.json"):
            return "the lock settings themselves"
        rel = path.split(BOT)[-1] if BOT in path else ""
        if rel and PATH.match(rel):
            return f"{rel} is protected"
        m = re.match(r"strategies/(\w+)\.py$", rel)
        if m and m[1] in locked:
            return f"{m[1]} is locked; a changed idea is a new idea"
    if tool == "Bash":
        cmd = inp.get("command", "")
        for part in re.split(r"&&|\|\||;|\n", cmd):
            target = PATH.search(part) or re.search(r"strategies/(" + "|".join(locked or ["$^"]) + r")\.py", part)
            if target and (WRITES.search(part) or re.search(r">\s*\S*" + re.escape(target[0]), part)):
                if "STOP.flag" in target[0] and not re.search(r"\b(rm|mv|unlink|truncate|git)\b|-delete|remove|unlink", part):
                    continue                           # creating STOP.flag is always allowed
                return f"this command could change {target[0]}"
            if re.search(r"\.claude/settings\.json", part) and WRITES.search(part):
                return "the lock settings themselves"
        if HIDDEN.search(cmd):
            return "hidden data opens only through backtest.py --final"
        if re.search(r"\b(cat|less|head|tail|grep|source)\b[^|;&]*\.env(\s|$)", cmd):
            return "secrets file"
    return ""


if __name__ == "__main__":
    from pathlib import Path
    e = json.load(sys.stdin)
    f = Path(__file__).parents[1] / "strategies/LOCK.json"
    why = verdict(e.get("tool_name", ""), e.get("tool_input", {}), tuple(json.loads(f.read_text())) if f.exists() else ())
    if why:
        print(f"Blocked by the trading bot's lock: {why}. Ask the owner; only a person changes this.", file=sys.stderr)
        sys.exit(2)
