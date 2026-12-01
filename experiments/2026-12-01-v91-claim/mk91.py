"""v91 arms: a copy of an upload folder (BASE, mkup.py of bots/v15 with icpt.py) with MAPCFG overrides appended to its
mapcfg.py.
  python3 -I mk91.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk91.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
andoya: seat A core (2,5), seat B core (20,5). The andoya seat lists below are the v67 ones (mapcfg.py) with the claim
tiles appended (tiles91.py: TF built a sentinel there in 23 of 23 server losses v55-v69 at r59 / r78 / r126 / r128 /
r130; our own buildings stood there in 0 of 23 server and 0 of 6 local andoya-B games)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
A_LIST = ((9, 5), (10, 5), (10, 2), (10, 6), (9, 4), (10, 4), (8, 4), (10, 9), (9, 3), (10, 8), (9, 6), (9, 7), (8, 7),
          (10, 12))
B_LIST = ((14, 5), (13, 5), (13, 2), (13, 6), (14, 4), (13, 4), (15, 4), (13, 9), (14, 3), (13, 8), (14, 6), (14, 7),
          (15, 7), (13, 12))
B_CLAIM = ((18, 9), (17, 10), (22, 7), (23, 5), (22, 5))
ICPT = (50, 10, 3, 6)
ARMS = {
    "I": {"andoya": {"land.intercept": ICPT}},
    "IC": {"andoya": {"land.intercept": ICPT,
                      "land.mines": (1000, ((2, 5), A_LIST), ((20, 5), B_LIST + B_CLAIM))}},
    "IA": {"andoya": {"land.intercept": ICPT + ((2, 5),)}},
    "C": {"andoya": {"land.mines": (1000, ((2, 5), A_LIST), ((20, 5), B_LIST + B_CLAIM))}},
}


def text(arm):
    s = "\n# v91 arm %s (experiments/2026-12-01-v91-claim/mk91.py)\n" % arm
    for m, o in ARMS[arm].items():
        s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, o)
    return s


def main():
    if sys.argv[1] == "--write":
        p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
        open(p, "a").write(text(sys.argv[2]))
        print("appended", sys.argv[2], "to", p)
        return
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        d = os.path.join(out, arm)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(base, d)
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


main()
