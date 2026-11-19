"""Decode the 35 baseline replays (kept outside the repo) and print (1) what the match-info turret counts mean and
(2) titanium collected by both sides at fixed rounds.
Usage: python3 -I experiments/2026-11-19-baseline-top5/check_economy.py REPLAY_DIR
"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"
R = sys.argv[1]
T = decode.TURRETS
CHECK = (50, 100, 150, 200, 400, 999)
checked = eq_alive = eq_built = 0
ratios = {r: [] for r in CHECK}
for f in sorted(glob.glob(os.path.join(HERE, "match_info", "*.json"))):
    d = json.load(open(f))
    m = d["match"]
    us = "A" if m["teamAId"] == OURS else "B"
    them = "B" if us == "A" else "A"
    opp = m["team%sName" % them]
    for g in sorted(d["games"], key=lambda g: g["gameNumber"]):
        out = decode.decode(os.path.join(R, "%s_game_%s.replay26" % (m["id"], g["gameNumber"])))
        rounds = out["rounds"]
        last = rounds[-1]
        for side in "AB":
            mi = {k: v for k, v in (g["turrets" + side] or {}).items() if v}
            alive = {k: last[side]["kinds"].get(k, 0) for k in T if last[side]["kinds"].get(k, 0)}
            built = {k: out["result"]["built"][side].get(k, 0) for k in T if out["result"]["built"][side].get(k, 0)}
            checked += 1
            eq_alive += mi == alive
            eq_built += mi == built
        cells = []
        for r in CHECK:
            if r < len(rounds):
                a, b = rounds[r][us]["titanium_collected"], rounds[r][them]["titanium_collected"]
                cells.append("r%d %d/%d" % (r, a, b))
                ratios[r].append(a / b if b else float("inf"))
        print("%-13s g%d %-9s %-19s us/them titanium_collected: %s" % (opp, g["gameNumber"], g["mapName"], g["winCondition"], "  ".join(cells)))
print("turret meaning: team-games=%d  match_info==built_total: %d  match_info==alive_at_last_round: %d" % (checked, eq_built, eq_alive))
for r in CHECK:
    v = [x for x in ratios[r] if x != float("inf")]
    if v:
        print("round %4d: games=%2d  ours/theirs titanium_collected median=%.2f  min=%.2f  max=%.2f  games with ours>=theirs: %d" % (
            r, len(ratios[r]), statistics.median(v), min(v), max(v), sum(x >= 1 for x in ratios[r])))
