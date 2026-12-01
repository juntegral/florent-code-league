"""v124 arms: a copy of the base upload folder (mkup.py of bots/v15 -> v75) with one MAPCFG line appended for one seat
(docs/build-v124-clankers-crossing-mines-2026-12-01.md).
  python3 -I mk124.py BASEDIR OUTROOT ARM
ARMS (seat keys only; the other seat and other maps untouched):
  dovre seat A (core (2,2)): Clankers' r0/r3 raider crosses (17,8) r45-49, (14,5) r51-55, (13,5) r52-56 (ana/tilepass.py);
  TF's walkers (17,8) r79 / r90, (14,5) r85 / r96. Our builder 2 stands at (13,7) r24, builder 3 at (9,5) r44-48.
  DA1  choke.mines (13,5) by builder 3, from 40, near 6, r_end 52
  DA2  choke.mines (14,5) by builder 3, from 40, near 6, r_end 52
  DA3  choke.mines (17,7) by builder 2, from 20, near 6, r_end 44
  DA4  choke.mines (13,5) by builder 2, from 20, near 6, r_end 44
  DA5  choke.mines (14,5) by builder 2, from 20, near 6, r_end 44
  tjorn seat B (core (17,13)): Clankers' r0 raider crosses (21,3) r53-57 (then (21,9) r59-63, my core r60-64); TF's
  walkers (21,3) r45-50 / r57-61. Our builders pass (21,4) r41-46.
  TB1-TB4  choke.mines (21,3) by builder 1 / 2 / 3 / 0, from 40, near 6, r_end 52
  samso seat A (core (3,5)): Clankers' r0 raider walks row 2 west: (13,2) r29-32, (12,2) r30-33, (11,2) r31-34; TF's walker
  (11,2) r99. Our builder 3 stands on (10,2) at r26 (Clankers games; not in TF games), builder 1 on (11,3) r23.
  SA1  choke.mines (11,2) by builder 3, from 20, near 6, r_end 30
  SA2  choke.mines (12,2) by builder 3, from 20, near 6, r_end 30
  SA3  choke.mines (11,2) by builder 1, from 20, near 6, r_end 30
"""
import os
import shutil
import sys

ARMS = {
    "DA1": ("dovre@2,2", {"choke.mines": (52, ((2, 2), ((13, 5),), {"n": 3, "from": 40, "near": 6}))}),
    "DA2": ("dovre@2,2", {"choke.mines": (52, ((2, 2), ((14, 5),), {"n": 3, "from": 40, "near": 6}))}),
    "DA3": ("dovre@2,2", {"choke.mines": (44, ((2, 2), ((17, 7),), {"n": 2, "from": 20, "near": 6}))}),
    "DA4": ("dovre@2,2", {"choke.mines": (44, ((2, 2), ((13, 5),), {"n": 2, "from": 20, "near": 6}))}),
    "DA5": ("dovre@2,2", {"choke.mines": (44, ((2, 2), ((14, 5),), {"n": 2, "from": 20, "near": 6}))}),
    "TB1": ("tjorn@17,13", {"choke.mines": (52, ((17, 13), ((21, 3),), {"n": 1, "from": 40, "near": 6}))}),
    "TB2": ("tjorn@17,13", {"choke.mines": (52, ((17, 13), ((21, 3),), {"n": 2, "from": 40, "near": 6}))}),
    "TB3": ("tjorn@17,13", {"choke.mines": (52, ((17, 13), ((21, 3),), {"n": 3, "from": 40, "near": 6}))}),
    "TB4": ("tjorn@17,13", {"choke.mines": (52, ((17, 13), ((21, 3),), {"n": 0, "from": 40, "near": 6}))}),
    "SA1": ("samso@3,5", {"choke.mines": (30, ((3, 5), ((11, 2),), {"n": 3, "from": 20, "near": 6}))}),
    "SA2": ("samso@3,5", {"choke.mines": (30, ((3, 5), ((12, 2),), {"n": 3, "from": 20, "near": 6}))}),
    "SA3": ("samso@3,5", {"choke.mines": (30, ((3, 5), ((11, 2),), {"n": 1, "from": 20, "near": 6}))}),
    # the held v121 samso A line (bots/v15/mapcfg.py, commented out until the final upload), to test SA1 beside it
    "V121": ("samso@3,5", {'land.ring': (8, ((3, 5), ((9, 10, 'm'),), {'n': 0, 'orth': True})), 'land.mines': (1000, ((3, 5), ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)), {'n': 3, 'order': True}), ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)), {'n': 2})), 'land.intercept': (64, 150, 3, 6, (3, 5), None, 0, 14, 1)}),
}


def main():
    base, out, arm = sys.argv[1], sys.argv[2], sys.argv[3]
    d = os.path.join(out, arm)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    lines = []
    for a in arm.split("+"):           # "DA1+TB2": both lines (the combined arm)
        k, v = ARMS[a]
        lines.append("\n# v124 arm %s (experiments/2026-12-01-v124-clankers-crossing/mk124.py)\n" % a)
        lines.append("MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (k, k, v))
    open(os.path.join(d, "mapcfg.py"), "a").write("".join(lines))
    print(arm, d)


if __name__ == "__main__":
    main()
