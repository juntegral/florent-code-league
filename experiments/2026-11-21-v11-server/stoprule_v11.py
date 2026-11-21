#!/usr/bin/env python3
"""S1 stop-rule check for v11 (server version 10; a copy of experiments/2026-11-21-v10-server/stoprule.py with v10 -> v11 and v10 added as a second baseline) (docs/decisions.md:355-359, applied by docs/selection-argument-homecut.md section 8 and
docs/decisions.md:678): (1) timed-out turns or errors of ours in the server games (tools/replay/losstag.py execution:
tle events and stdout errors of our side), (2) compare 5 10 --set band (compare_5_10.txt: dd <= -2 SE overall or a clearly
worse opponent, ops/challenge.py k10_verdict), (3) 5m + Leviathan band wins out of 14 (stop at 9 or fewer), plus the
economy map (oresund) results of v11, of v4d and of v10 (version 9 band games) on the same blocks; per-opponent combat wins.
  python3 -I experiments/2026-11-21-v11-server/stoprule_v11.py > stoprule.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import games_v11  # noqa: E402
losstag = rr.losstag

G = games_v11.games()
v11 = [g for g in G if g["version"] == 10]
v10b = [g for g in G if g["version"] == 9]
v4d = [g for g in G if g["version"] == 5]
tle = err = 0
bad = []
for g in v11:
    m = losstag.analyze(rr.open_game(g), g["us"])["metrics"]["execution"]
    t = m.get("tle_turns") or 0
    e = m.get("stdout_errors") or 0
    if t or e:
        bad.append((g["gid"], m))
    tle += t
    err += e
print("(1) v11 server games %d: our timed-out turns %d, stdout errors %d %s" % (len(v11), tle, err, bad[:5]))
print("    execution metric keys (one game): %s" % sorted(losstag.analyze(rr.open_game(v11[0]), v11[0]["us"])["metrics"]["execution"]))
band = [g for g in v11 if g["kind"] == "unrated"]
for opp in ("5m", "Leviathan"):
    xs = [g for g in band if g["opponent"] == opp]
    print("(3) band %s: %d/%d won %s" % (opp, sum(1 for g in xs if g["won"]), len(xs), [(g["map"], g["won"]) for g in xs]))
ml = [g for g in band if g["opponent"] in ("5m", "Leviathan")]
w = sum(1 for g in ml if g["won"])
print("(3) 5m + Leviathan: %d/%d -> %s (stop at 9 or fewer of 14)" % (w, len(ml), "stop" if w <= 9 else "no stop"))
eco = [g for g in band if g["map"] == "oresund"]
print("    economy map oresund, v11: %d/%d won %s" % (sum(1 for g in eco if g["won"]), len(eco), [(g["opponent"][:9], g["won"], g["win_condition"]) for g in eco]))
e4 = [g for g in v4d if g["map"] == "oresund"]
print("    economy map oresund, v4d same opponents: %d/%d won" % (sum(1 for g in e4 if g["won"]), len(e4)))
for opp in sorted(set(g["opponent"] for g in v4d)):
    xs = [g for g in v4d if g["opponent"] == opp and g["map"] != "oresund"]
    ys = [g for g in band if g["opponent"] == opp and g["map"] != "oresund"]
    zs = [g for g in v10b if g["opponent"] == opp and g["map"] != "oresund"]
    print("    combat maps %-22s v4d %2d/%2d (%.2f)  v10 %d/%d  v11 %d/%d" % (opp, sum(1 for g in xs if g["won"]), len(xs),
                                                             sum(1 for g in xs if g["won"]) / float(len(xs)), sum(1 for g in zs if g["won"]), len(zs),
                                                             sum(1 for g in ys if g["won"]), len(ys)))
e9 = [g for g in v10b if g["map"] == "oresund"]
print("    economy map oresund, v10 same blocks: %d/%d won" % (sum(1 for g in e9 if g["won"]), len(e9)))
for opp in ("5m", "Leviathan"):
    zs = [g for g in v10b if g["opponent"] == opp]
    print("    (reference) v10 band %s: %d/%d %s" % (opp, sum(1 for g in zs if g["won"]), len(zs), [(g["map"], g["won"]) for g in zs]))
