"""M1' count, part J: the e13 scene (ni27.json, Erebus hallands, gid 2e944f24..._5, ore (13, 5)) from the replay truth of the server game and the DL
lines of the pkg2log copy (scratch arg11mat): the ring starts/ends on the ore, the building history of the 8 ring tiles, who built what there in
[480, 560], the fires at the ring tiles in [600, 660]. Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/e13_trace.py > experiments/2026-11-27-m1p-count/e13_trace.md"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
import common27 as common  # noqa: E402
import truth  # noqa: E402

GID = "2e944f24-c948-4edb-8bd6-cd65522a98e3_game_5"
O = (13, 5)
gs, _ = common.load27()
g = [x for x in gs if x["gid"] == GID][0]
assert not g["holdout"] and g["map"] not in common.SEEN_FORBID
T = truth.Truth(g["path"])
print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/e13_trace.py > experiments/2026-11-27-m1p-count/e13_trace.md\n")
print("seat", g["seat"], "map", g["map"])
print("\nDL ring lines on the ore (pkg2log copy, ring job/pause omitted):")
for l in open(os.path.join(common.WORK27, GID, "rec_pkg2log.err"), errors="replace"):
    if l.startswith("DL pkg2 ring") and " %d,%d " % O in l and "ring job" not in l and "ring pause" not in l:
        print("  " + l.rstrip())
    if l.startswith("DL task_drop") and " %d,%d " % O in l:
        print("  " + l.rstrip())
tiles = [(O[0] + dx, O[1] + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
print("\nbuilding history [r_place, r_remove, kind, team(0=A,1=B), id]:")
for v in tiles:
    print("  %s %s %s" % (v, T.env(*v), T.blds.get(v)))
print("\nbuilds on the 9 tiles in [480, 560] (round, builder id, tile, builder team):")
for e in T.events:
    if e[1] == "build" and (e[3], e[4]) in tiles and 480 <= e[0] <= 560:
        print("  ", e[0], e[2], (e[3], e[4]), T.bot_team.get(e[2]))
print("\nfires at the 9 tiles in [600, 660] (round, from, to):")
for e in T.events:
    if e[1] == "fire" and (e[4], e[5]) in tiles and 600 <= e[0] <= 660:
        print("  ", e[0], (e[2], e[3]), (e[4], e[5]))
