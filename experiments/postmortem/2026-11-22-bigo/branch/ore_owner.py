"""Who built a harvester on one contested ore tile in the local branch replays (pm_branch.py work folder), up to the
window's end: fano (8,1) in game 1 and tjorn (8,16) in game 2, branch at r0, 80-round window. Prints (round, team).
Usage: python3 -I ore_owner.py > ore_owner.txt"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
W = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/pm-bigo/branch/"
for g, ore in ((1, (8, 1)), (2, (8, 16))):
    for alt in ("none", "tifirst", "claimfirst", "tifirst+claimfirst", "nmax", "nmax+tifirst+claimfirst"):
        p = os.path.join(W, "g%d" % g, "R0_H80", alt + ".replay26")
        d = decode.decode(p)
        ev = [(e[0], e[3]) for e in d["events"] if e[1] == "place" and e[4] == "harvester" and (e[5], e[6]) == ore]
        a = [(e[0], e[5], e[6]) for e in d["events"] if e[1] == "place" and e[4] == "harvester" and e[3] == "A"][:4]
        print("game %d R0_H80 %-24s ore %s harvester placed (round, team): %s | our first harvesters (r, x, y): %s" % (g, alt, ore, ev, a))
