"""v97 arms: a copy of an upload folder (BASE, mkup.py / bots/arch/mk.py of bots/v15) with MAPCFG overrides appended to its
mapcfg.py and bots/v15/antilau.py copied in (v97: a mode that swaps land.mines re-reads the list).
  python3 -I mk97.py BASEDIR OUTROOT ARM ...     (OUTROOT/ARM is (re)made)
  python3 -I mk97.py --write ARM                 (append the arm to bots/v15/mapcfg.py)
senja (cores (18,3) seat A, (18,21) seat B): TF throws two builders from its wall launcher onto (18,10) (seat A) /
(18,15) (seat B) at r17 and r20 in every server loss v60-v69 (loss.py; 16 + 9 games), they build the sentinels that kill
my core (r156-164 seat A). A thrown bot landing on an enemy mine sets it off (doc: Mine) and takes 40 = its HP.
aland (cores (3,3) / (27,27), point mirror x' = 31 - x): enemy builders walk in over my own conveyors through the
corridors (my corridor mines are built over by my lines r39-49, loss.py events) and stand on tiles my buildings almost
never use (tiles97.py: seat A (7,5) ours 2/39 games, enemy in 11 lost; (8,5) 7/39, 11; (5,7) 4/39, 12)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SJ_A = ((22, 12), (23, 12), (25, 12), (22, 13), (23, 13), (25, 13), (0, 12), (0, 13))
SJ_B = ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (0, 13), (0, 12))
SJ_MODE = (("lam.tier", False), ("defense.rush_ammo", 10 ** 6), ("strike.depart_volt", 10 ** 6))
SJ_LAND_ONLY = (1000, ((18, 3), ((18, 10),)), ((18, 21), ((18, 15),), {"n": 3}))
AL_A = ((7, 5), (8, 5), (5, 7))
AL_B = tuple((31 - x, 31 - y) for x, y in AL_A)
ICPT = (64, 10, 3, 6)
ARMS = {
    # senja: the landing tile first in each seat's list; after the launcher sighting keep only the landing tile
    "S1": {"senja": {"land.mines": (1000, ((18, 3), ((18, 10),) + SJ_A), ((18, 21), ((18, 15),) + SJ_B, {"n": 3})),
                     "antilau.mode": SJ_MODE + (("land.mines", SJ_LAND_ONLY),)}},
    # aland: stand-tile mines (builder 3 after its choke mines) + land.intercept, both seats
    "A1": {"aland": {"land.mines": (1000, ((3, 3), AL_A, {"n": 3, "from": 20}), ((27, 27), AL_B, {"n": 3, "from": 20})),
                     "land.intercept": ICPT}},
    "A2": {"aland": {"land.intercept": ICPT}},
    "A3": {"aland": {"land.mines": (1000, ((3, 3), AL_A, {"n": 3, "from": 20}), ((27, 27), AL_B, {"n": 3, "from": 20}))}},
}
# S2: as S1 but builder 0 (born r0, 13 steps to the landing tile's neighbour: mine by ~r14 < TF's r17 landing) is each
# seat's land builder (S1: builder 1 reached it r17+, local replay s1tf; it then built the antilau sentinel instead)
SJ_LAND_ONLY0 = (1000, ((18, 3), ((18, 10),), {"n": 0}), ((18, 21), ((18, 15),), {"n": 0}))
ARMS["S2"] = {"senja": {"land.mines": (1000, ((18, 3), ((18, 10),) + SJ_A, {"n": 0}),
                                       ((18, 21), ((18, 15),) + SJ_B, {"n": 0})),
                        "antilau.mode": SJ_MODE + (("land.mines", SJ_LAND_ONLY0),)}}
# S3: seat A as S2 (builder 0, landing tile first, list order); seat B left as the base (S2 seat B lost the tf68 senja B
# puppet r558 / r637 where S1 won r1000: builder 0 taken from seat B's opening costs more than it saves there)
SJ_LAND_ONLY_A = (1000, ((18, 3), ((18, 10),), {"n": 0}))
ARMS["S3"] = {"senja": {"land.mines": (1000, ((18, 3), ((18, 10),) + SJ_A, {"n": 0}), ((18, 21), SJ_B, {"n": 3})),
                        "antilau.mode": SJ_MODE + (("land.mines", SJ_LAND_ONLY_A),)}}
ARMS["X"] = dict(ARMS["S3"], **ARMS["A1"])
ARMS["S1A1"] = dict(ARMS["S1"], **ARMS["A1"])


def text(arm):
    s = "\n# v97 arm %s (experiments/2026-12-01-v97-aland-senja/mk97.py)\n" % arm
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
        shutil.copy(os.path.join(ROOT, "bots", "v15", "antilau.py"), os.path.join(d, "antilau.py"))
        open(os.path.join(d, "mapcfg.py"), "a").write(text(arm))
        print(arm, ARMS[arm])


main()
