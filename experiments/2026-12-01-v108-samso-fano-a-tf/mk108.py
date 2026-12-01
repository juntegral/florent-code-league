"""v108 arms (docs/build-v108-samso-fano-a-tf-2026-12-01.md): a copy of an upload folder (BASE, mkup.py of bots/v15) with
MAPCFG overrides appended to its mapcfg.py.
  python3 -I mk108.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk108.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
samso / fano seat A v TF: TF's builder walks (samso: thrown to (9,10) r8, then on foot) to my core's far side and lingers
there for tens of rounds building sentinels (samso (7,1) r32-44, (3-4,1-3) r53+; fano (2-3,8-10) r20-76). It senses my
hidden mines next to it (server v69 samso: walked round (4,11); v78 fano: attacked (3,9) r38-43), so mines on its walk do
not kill it (why v86 S1 beat the scripted puppet 6/6 and lost the server 0-10). land.intercept (icpt.py, v91): a home
builder that sees an enemy builder lingering within r2 of my core builds a spike beside it (12 every 4 rounds, R-SPK-01)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SA, FA = (3, 5), (3, 3)     # my core tile, seat A

ARMS = {
    "I1": {"samso": {"land.intercept": (64, 10, 3, 6, SA)}, "fano": {"land.intercept": (64, 10, 3, 6, FA)}},
    "I2": {"samso": {"land.intercept": (80, 10, 4, 8, SA)}, "fano": {"land.intercept": (64, 10, 4, 8, FA)}},
    "S1": {"samso": {"land.intercept": (64, 10, 3, 6, SA)}},
    "F1": {"fano": {"land.intercept": (64, 10, 3, 6, FA)}},
    # I3: fano from r15 (I1 fired at r7 on TF's builder 0 by (7,7), which my opening spikes already meet; tf78b s1 W->L)
    # S2: samso only, armed per builder by an enemy builder within r2 by r30 (S1 lost the mirror 6/6 and SPIKER 6/6:
    # it chased their r41+ / r56+ builders)
    "S2": {"samso": {"land.intercept": (64, 10, 3, 6, SA, None, 0, 30)}},
    "S3": {"samso": {"land.intercept": (64, 10, 3, 6, SA, None, 0, 14)}},
    # S4: S3 + r_from 28 (S3 lost the old v48 TF puppet 2/2, V75 2/2 W: its r15-20 spikes beside the walking builder
    # took builder 2 off my first Ti harvester (7,9), Ti collected 0)
    "S4": {"samso": {"land.intercept": (64, 10, 3, 6, SA, None, 28, 14)}},
    # S5: S3 with keep 150 (a spike only while the stock keeps 150 after it; S4 = V75 game for game: nobody armed sees it
    # at (7,1))
    "S5": {"samso": {"land.intercept": (64, 150, 3, 6, SA, None, 0, 14)}},
    "I3": {"samso": {"land.intercept": (64, 10, 3, 6, SA)}, "fano": {"land.intercept": (64, 10, 3, 6, FA, None, 15)}},
}


def text(arm):
    s = "\n# v108 arm %s (experiments/2026-12-01-v108-samso-fano-a-tf/mk108.py)\n" % arm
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


if __name__ == "__main__":
    main()
