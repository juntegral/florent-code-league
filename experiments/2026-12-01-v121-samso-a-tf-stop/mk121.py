"""v121 arms (docs/build-v121-samso-a-tf-stop-2026-12-01.md): a copy of an upload folder (BASE, mkup.py / bots/arch/mk.py
v75 of bots/v15) with seat-scoped MAPCFG lines (samso seat A, core (3,5): key "samso@3,5", mapid.py v103) appended to its
mapcfg.py.
  python3 -I mk121.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk121.py --show ARM                  (print the lines)
samso seat A v TF, server v84-v88 (S5 = v108 land.intercept on the map key): TF's walker sees the r20 spikes, walks round
them on x=2 / x=1 and stands (7,1) r40-44 -> sentinel (8,1) r44, (4,1) r47-52 -> (4,0) r52, (5,4) r86-96 -> (6,4) r92;
my builder 0 spends r20-34 on the spikes and the chase and never builds the (7,9) Ti harvester (Ti collected 0 to r150)."""
import os
import shutil
import sys

KEY = "samso@3,5"
SA = (3, 5)
ARMS = {
    # S5 off on seat A (the v81 samso A play)
    "A0": {"land.intercept": False},
    # S5 armed as before, but a foe only where it stands (ninth element `still`, v121)
    "A1": {"land.intercept": (64, 150, 3, 6, SA, None, 0, 14, 1)},
    "A2": {"land.intercept": (64, 30, 3, 6, SA, None, 0, 14, 1)},
    # a hidden mine on TF's landing tile (9,10) before its r8 landing (every samso A server game v66-v88: the walker is
    # thrown from (14,11) and lands (9,10) r8); land.ring (ring.py) builder n, orthogonal stand, until r_end
    "L0": {"land.ring": (8, (SA, ((9, 10, "m"),), {"n": 0, "orth": True}))},
    "L1": {"land.ring": (8, (SA, ((9, 10, "m"),), {"n": 1, "orth": True}))},
    # builder 1 (idle r2-r9 by my core in the base) steps and lays in the same turn (ring seat option "now", v121)
    "N1": {"land.ring": (8, (SA, ((9, 10, "m"),), {"n": 1, "orth": True, "now": True}))},
    "N2": {"land.ring": (8, (SA, ((9, 10, "m"),), {"n": 2, "orth": True, "now": True}))},
}
# the v76 samso land.mines with seat A's list in list order (landmine seat option "order"): with builder 0 away r1-r12
# the core spawns builder 3 on (5,7), where (9,4) ties (8,11) on distance and wins on tile index (L0: (8,11) never laid)
LM_ORDER = {"land.mines": (1000, (SA, ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1),
                                       (8, 0)), {"n": 3, "order": True}),
                           ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17),
                                       (22, 15)), {"n": 2}))}
ARMS["L0o"] = dict(ARMS["L0"], **LM_ORDER)
ARMS["L0oa1"] = dict(ARMS["L0o"], **ARMS["A1"])
for _k, _v in list(ARMS.items()):
    if _k.startswith(("L", "N")):
        ARMS[_k + "a0"] = dict(_v, **ARMS["A0"])
        ARMS[_k + "a1"] = dict(_v, **ARMS["A1"])


def text(arm):
    s = "\n# v121 arm %s (experiments/2026-12-01-v121-samso-a-tf-stop/mk121.py)\n" % arm
    s += "MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (KEY, KEY, ARMS[arm])
    return s


def main():
    if sys.argv[1] == "--show":
        print(text(sys.argv[2]))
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
