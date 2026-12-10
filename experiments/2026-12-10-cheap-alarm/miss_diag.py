#!/usr/bin/env python3
"""Post-hoc diagnosis (NOT preregistered): why did both alarms miss M2 and M3?
For rounds f-10..f+5 print our harvesters, connected harvesters, cut tiles, and the Chebyshev distance from the
nearest enemy builder to our core and to our nearest harvester, plus our territory share.
Usage: python3 -I experiments/2026-12-10-cheap-alarm/miss_diag.py REPLAY_DIR
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "replay"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import graphfeat as G  # noqa: E402
from alarm import find  # noqa: E402

CASES = [("M2", "8eb799a5", 4, "A", 8), ("M3", "8a850dd8", 7, "B", 9)]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


print("$ python3 -I experiments/2026-12-10-cheap-alarm/miss_diag.py <replay dir>")
for fid, mid, g, us, f in CASES:
    p = find(sys.argv[1], mid, g)
    G.refuse_holdout(p)
    them = G.other(us)
    for st in G.iter_states(p):
        if st.r < f - 10:
            continue
        if st.r > f + 5:
            break
        c = G.compact(G.features(st, us))
        core = st.core_tiles(us)
        harv = [(e["x"], e["y"]) for e in st.ents if e["team"] == us and e["kind"] == "harvester"]
        eb = [(e["x"], e["y"]) for e in st.bots[them]]
        dcore = min((cheb(b, t) for b in eb for t in core), default=None)
        dharv = min((cheb(b, h) for b in eb for h in harv), default=None)
        print("%s r%d harv=%d conn=%d cuts=%d enemy_builder_cheb_core=%s cheb_harv=%s share=%s"
              % (fid, st.r, c["harv"], c["conn"], c["cuts"], dcore, dharv, c["share"]))
