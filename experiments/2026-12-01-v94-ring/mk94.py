"""v94 arms: a copy of an upload folder (BASE = mkup.py of bots/v15 with ring.py) with MAPCFG overrides appended to its
mapcfg.py (as mk91.py). Both seats of a map are in each arm; seats are judged apart (only my seat plays the arm).
  python3 -I mk94.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk94.py --print ARM                  (the MAPCFG text of an arm)
Arms: R = land.ring (corner spikes + approach mines, docs/pantheon-center-2026-12-01.md R3-R7),
      I = land.intercept (v91 values, both seats), RI = both."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# per map: (core top-left, tiles in order) per seat; (x, y) spike, (x, y, "m") mine
RING = {
    "heimaey": (((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4), (7, 6, "m"))),
                ((21, 13), ((20, 12), (23, 12), (20, 15), (23, 15), (18, 13, "m"), (20, 11, "m")))),
    "hallands": (((1, 1), ((3, 3), (3, 0), (0, 3))),
                 ((28, 28), ((27, 27), (30, 27), (27, 30), (24, 25, "m")))),
    "samso": (((3, 5), ((5, 4), (5, 7), (2, 7), (2, 4))),
              ((21, 19), ((20, 18), (23, 18), (20, 21), (23, 21)))),
    "sognefjord": (((2, 11), ((1, 10), (4, 10), (1, 13), (4, 13))),
                   ((32, 11), ((31, 10), (34, 10), (31, 13), (34, 13)))),
}
R_END = 1000
ICPT = (50, 10, 3, 6)


# sognefjord (main session 12-01: top priority): the v67 landing-tile lists (mapcfg.py base dict, ordered by how often the
# top teams landed there, v43-v49) that v82 turned off for its r0-r70 economic opening. Thrown intruders enter my side at
# r53 (seat A) / r78 (seat B) median (experiments/2026-12-01-v91-claim/intruders_summary.txt), so the list starts at r40
# with builder 2 (the v82 opening's two economy builders keep their order).
SOG_A = ((14, 11), (14, 12), (14, 10), (16, 8), (16, 11), (16, 10), (15, 11), (15, 12), (15, 10), (15, 13), (15, 9), (16, 9),
         (16, 13), (14, 8))
SOG_B = ((21, 11), (21, 12), (21, 10), (19, 8), (19, 11), (19, 10), (20, 11), (20, 12), (20, 10), (20, 13), (20, 9), (19, 9),
         (19, 13), (21, 8))
SOG_OPT = {"n": 2, "from": 40}
GATE = 50


def sog_cfg(arm):
    """Arms S<letters>: M = landing mines back, I = intercept, G = corner ring gated on an enemy builder within r2 50."""
    o = {}
    if "M" in arm:
        o["land.mines"] = (1000, ((2, 11), SOG_A, dict(SOG_OPT)), ((32, 11), SOG_B, dict(SOG_OPT)))
    if "I" in arm:
        o["land.intercept"] = ICPT
    if "G" in arm:
        o["land.ring"] = (R_END,) + tuple((c, t, {"n": 3, "gate": GATE}) for c, t in RING["sognefjord"])
    return {"sognefjord": o}


# arm M3 (user notes 2026-12-01, source: user, on 708fcbb3 g4 / 59235f4e g5): mines on 3 of the 4 core corners, all but
# the corner nearest the map centre (decoded: in those games the corner builds are spikes, and the skipped corner is the
# map-edge one; tested as the user described).
M3 = {
    "heimaey": (((3, 5), ((5, 4, "m"), (2, 7, "m"), (2, 4, "m"))), ((21, 13), ((23, 12, "m"), (20, 15, "m"), (23, 15, "m")))),
    "hallands": (((1, 1), ((0, 0, "m"), (3, 0, "m"), (0, 3, "m"))), ((28, 28), ((30, 27, "m"), (27, 30, "m"), (30, 30, "m")))),
    "samso": (((3, 5), ((5, 4, "m"), (2, 7, "m"), (2, 4, "m"))), ((21, 19), ((23, 18, "m"), (20, 21, "m"), (23, 21, "m")))),
}


def arm_cfg(arm, maps=None):
    if arm.startswith("S"):
        return sog_cfg(arm[1:])
    if arm == "M3":
        return {m: {"land.ring": (R_END,) + M3[m]} for m in M3}
    out = {}
    for m in (maps or RING):
        o = {}
        if "R" in arm:
            o["land.ring"] = (R_END,) + tuple(RING[m])
        if "I" in arm:
            o["land.intercept"] = ICPT
        out[m] = o
    return out


def text(arm, cfg=None):
    s = "\n# v94 arm %s (experiments/2026-12-01-v94-ring/mk94.py)\n" % arm
    for m, o in (cfg or arm_cfg(arm)).items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    if sys.argv[1] == "--print":
        print(text(sys.argv[2]))
        return
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, arm_cfg(arm))


if __name__ == "__main__":
    main()
