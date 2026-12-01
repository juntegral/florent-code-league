"""v98 arms: a copy of an upload folder (BASE) with MAPCFG overrides appended to its mapcfg.py (v87's mk87.py method).
  python3 -I mk98.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk98.py --write ARM                    (append the arm's override to bots/v15/mapcfg.py, once)
Arms (sognefjord; throw.siege = (dmax, barrier, harvester reach), throw.raid tuple = v82's with first/period/cap changed):
  G1  throw.siege (3, True, 4) on the current schedule (r40, every 40, 10 raiders)
  G2  G1 + early schedule: first raider r12, then every 30 (O(1) threw its two at r17/r19)
  G3  early schedule alone (no siege; isolates the timing)
  G4  G2 without barriers
  G5  G2 with the core-side ore barrier first (bar 2)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SEATS = (((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14), (20, 15), (19, 14))),
         ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14), (15, 15), (16, 14))))
EARLY = (12, 30, 10) + SEATS
SG = (3, True, 4)
ARMS = {
    "G1": {"throw.siege": SG},
    "G2": {"throw.siege": SG, "throw.raid": EARLY},
    "G3": {"throw.raid": EARLY},
    "G4": {"throw.siege": (3, False, 4), "throw.raid": EARLY},
    "G5": {"throw.siege": (3, 2, 4), "throw.raid": EARLY},
}
MAP = "sognefjord"


def line(arm):
    return "\n# v98 arm %s (experiments/2026-12-01-v98-others-defence/mk98.py)\nMAPCFG[%r] = dict(MAPCFG[%r], **%r)\n" % (
        arm, MAP, MAP, ARMS[arm])


if __name__ == "__main__":
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        s = open(p).read()
        assert "v98 arm" not in s
        open(p, "a").write(line(sys.argv[2]))
        print("wrote", sys.argv[2], ARMS[sys.argv[2]])
    else:
        base, out = sys.argv[1], sys.argv[2]
        for arm in sys.argv[3:]:
            dst = os.path.join(out, arm)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(base, dst)
            open(os.path.join(dst, "mapcfg.py"), "a").write(line(arm))
            print(arm, ARMS[arm])
