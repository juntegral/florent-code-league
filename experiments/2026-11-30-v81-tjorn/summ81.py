"""v81: one line per rungames game (res.jsonl): map seed A-B, winner (our side = the non-rusht/cutt one when the other is
a test bot; for X-v75 the left folder), round, Ti A/B, race marks counted (reroute / drop), tracebacks, tled, errors.
  python3 -I experiments/2026-11-30-v81-tjorn/summ81.py res.jsonl"""
import json
import sys

for ln in open(sys.argv[1]):
    g = json.loads(ln)
    mk = g.get("marks", {}).get("A", []) or []
    rr = sum(1 for m in mk if "reroute" in str(m))
    print("%-7s s%s %-5s v %-5s  win %s r%-4d %-14s Ti %5d / %-5d  reroute %d  tb %d tled %s err %s" % (
        g["map"], g["seed"], g["A"], g["B"], g["winner"], g["turns"], g["cond"][:14], g["tiA"], g["tiB"], rr,
        g["tracebacks"], sum(g["tled"].values()), len(g.get("errors") or {})))
