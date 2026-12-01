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


def arm_cfg(arm, maps=None):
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
