#!/usr/bin/env python3
"""S1 stop-rule check for v10 (docs/decisions.md:355-359, applied by docs/selection-argument-homecut.md section 8 and
docs/decisions.md:678): (1) timed-out turns or errors of ours in the server games (tools/replay/losstag.py execution:
tle events and stdout errors of our side), (2) compare 5 9 --set band (compare_5_9.txt: dd <= -2 SE overall or a clearly
worse opponent, ops/challenge.py k10_verdict), (3) 5m + Leviathan band wins out of 14 (stop at 9 or fewer), plus the
economy map (oresund) results of v10 and of v4d on the same blocks, and the two ladder games of version 9.
  python3 -I experiments/2026-11-21-v10-server/stoprule.py > stoprule.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
sys.path.insert(0, HERE)
import rr  # noqa: E402
import scene_server  # noqa: E402
losstag = rr.losstag

G = scene_server.games()
v10 = [g for g in G if g["version"] == 9]
v4d = [g for g in G if g["version"] == 5]
tle = err = 0
bad = []
for g in v10:
    m = losstag.analyze(rr.open_game(g), g["us"])["metrics"]["execution"]
    t = m.get("tle_turns") or 0
    e = m.get("stdout_errors") or 0
    if t or e:
        bad.append((g["gid"], m))
    tle += t
    err += e
print("(1) v10 server games %d: our timed-out turns %d, stdout errors %d %s" % (len(v10), tle, err, bad[:5]))
print("    execution metric keys (one game): %s" % sorted(losstag.analyze(rr.open_game(v10[0]), v10[0]["us"])["metrics"]["execution"]))
band = [g for g in v10 if g["kind"] == "unrated"]
for opp in ("5m", "Leviathan"):
    xs = [g for g in band if g["opponent"] == opp]
    print("(3) band %s: %d/%d won %s" % (opp, sum(1 for g in xs if g["won"]), len(xs), [(g["map"], g["won"]) for g in xs]))
ml = [g for g in band if g["opponent"] in ("5m", "Leviathan")]
w = sum(1 for g in ml if g["won"])
print("(3) 5m + Leviathan: %d/%d -> %s (stop at 9 or fewer of 14)" % (w, len(ml), "stop" if w <= 9 else "no stop"))
eco = [g for g in band if g["map"] == "oresund"]
print("    economy map oresund, v10: %d/%d won %s" % (sum(1 for g in eco if g["won"]), len(eco), [(g["opponent"][:9], g["won"], g["win_condition"]) for g in eco]))
e4 = [g for g in v4d if g["map"] == "oresund"]
print("    economy map oresund, v4d same opponents: %d/%d won" % (sum(1 for g in e4 if g["won"]), len(e4)))
for opp in sorted(set(g["opponent"] for g in v4d)):
    xs = [g for g in v4d if g["opponent"] == opp and g["map"] != "oresund"]
    ys = [g for g in band if g["opponent"] == opp and g["map"] != "oresund"]
    print("    combat maps %-22s v4d %2d/%2d (%.2f)  v10 %d/%d" % (opp, sum(1 for g in xs if g["won"]), len(xs),
                                                             sum(1 for g in xs if g["won"]) / float(len(xs)), sum(1 for g in ys if g["won"]), len(ys)))
lad = [g for g in v10 if g["kind"] == "ladder"]
print("    ladder games of version 9 (queued): %s" % [(g["opponent"], g["map"], g["won"], g["win_condition"]) for g in lad])
