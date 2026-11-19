"""Summarize the baseline unrated challenges (v1 vs ladder top five) from saved `fcode match info --json` outputs.
Usage: python3 -I experiments/2026-11-19-baseline-top5/summarize.py
"""
import glob
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"

rows, ends, cond_count = [], [], {}
for f in sorted(glob.glob(os.path.join(HERE, "match_info", "*.json"))):
    d = json.load(open(f))
    m = d["match"]
    us = "A" if m["teamAId"] == OURS else "B"
    them = "B" if us == "A" else "A"
    opp = m["team%sName" % them]
    games = sorted(d["games"], key=lambda g: g["gameNumber"])
    wins = sum(1 for g in games if g["winnerId"] == OURS)
    print("%-13s match=%s us=%s result %d-%d" % (opp, m["id"][:8], us, wins, len(games) - wins))
    for g in games:
        res = "W" if g["winnerId"] == OURS else "L"
        cond = g["winCondition"]
        cond_count[cond] = cond_count.get(cond, 0) + 1
        if cond == "core_destroyed":
            ends.append(g["turnsPlayed"])
        ours_t = g["turrets%s" % us] or {}
        theirs_t = g["turrets%s" % them] or {}
        print("   g%d %-9s %s %-19s turns=%4d our_built=%s their_built=%s" % (
            g["gameNumber"], g["mapName"], res, cond, g["turnsPlayed"], ours_t, theirs_t))
        rows.append((opp, g["mapName"], res, cond, sum(ours_t.values()), sum(theirs_t.values()), theirs_t))
n = len(rows)
print("games=%d wins=%d losses=%d" % (n, sum(r[2] == "W" for r in rows), sum(r[2] == "L" for r in rows)))
print("win conditions:", dict(sorted(cond_count.items())))
print("core_destroyed end rounds: n=%d min=%d median=%s max=%d" % (len(ends), min(ends), statistics.median(ends), max(ends)))
print("turret counts are totals BUILT over the game (match info turretsA/B; equal to the decoder's result.built in 70/70 team-games, see check_economy.py)")
print("games where we built >=1 turret:", sum(r[4] > 0 for r in rows))
for kind in ("spike", "sentinel", "gunner", "launcher"):
    vals = [r[6].get(kind, 0) for r in rows]
    nz = [v for v in vals if v > 0]
    print("opponent %-8s: games with >=1: %2d/%d  range when present: %s" % (
        kind, len(nz), n, ("%d-%d" % (min(nz), max(nz))) if nz else "-"))
for mp in sorted({r[1] for r in rows}):
    sub = [r for r in rows if r[1] == mp]
    print("map %-9s conds=%s opp_turrets_built=%s" % (mp, sorted({r[3] for r in sub}), [r[5] for r in sub]))
