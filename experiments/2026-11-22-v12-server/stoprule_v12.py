#!/usr/bin/env python3
"""S1 stop-rule items for v12 (server version 11) against v11 (server version 10), the flags of docs/selection-argument-3.md
13.2 G7 (나) besides the paired compare (compare_10_11_band.txt): (1) timed-out turns or stdout errors of ours in the
version-11 games (tools/replay/losstag.py execution metrics, as experiments/2026-11-21-v11-server/stoprule_v11.py);
(3) 5m + Leviathan band wins out of 14 (stop at 9 or fewer: docs/decisions.md:355-359); the economy map (oresund)
results; per-opponent combat-map wins of version 10 and version 11 (material). Replays only through rr.open_game.

  python3 -I experiments/2026-11-22-v12-server/stoprule_v12.py > experiments/2026-11-22-v12-server/stoprule_v12.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import scenes_server as S  # noqa: E402
rr = S.rr
losstag = rr.losstag

print("$ python3 -I experiments/2026-11-22-v12-server/stoprule_v12.py")
v11 = [g for g in S.games(11) if g["map"] not in S.SEALED]
v10 = [g for g in S.games(10) if g["map"] not in S.SEALED]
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
print("(1) version-11 games %d: our timed-out turns %d, stdout errors %d %s" % (len(v11), tle, err, bad[:5]))
for opp in ("5m", "Leviathan"):
    xs = [g for g in v11 if g["opponent"] == opp]
    print("(3) %s: %d/%d won %s" % (opp, sum(1 for g in xs if g["won"]), len(xs), [(g["map"], g["won"]) for g in xs]))
ml = [g for g in v11 if g["opponent"] in ("5m", "Leviathan")]
w = sum(1 for g in ml if g["won"])
print("(3) 5m + Leviathan: %d/%d -> %s (stop at 9 or fewer of 14)" % (w, len(ml), "stop" if w <= 9 else "no stop"))
for tag, X in (("version 11", v11), ("version 10", v10)):
    eco = [g for g in X if g["map"] == "oresund"]
    print("    economy map oresund, %s: %d/%d won %s" % (tag, sum(1 for g in eco if g["won"]), len(eco),
                                                    [(g["opponent"][:9], g["won"], g["win_condition"]) for g in eco]))
for opp in sorted(set(g["opponent"] for g in v10 + v11)):
    a = [g for g in v10 if g["opponent"] == opp and g["map"] != "oresund"]
    b = [g for g in v11 if g["opponent"] == opp and g["map"] != "oresund"]
    print("    combat maps %-22s version 10 %d/%d  version 11 %d/%d" % (opp, sum(g["won"] for g in a), len(a),
                                                                       sum(g["won"] for g in b), len(b)))
print("    all: version 10 %d/%d, version 11 %d/%d" % (sum(g["won"] for g in v10), len(v10), sum(g["won"] for g in v11), len(v11)))
print("EXIT lines: none")
