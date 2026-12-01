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
# S4: S2/S3 laid no mine on (18,10) (local replay p_S2 tf68 s1: builder 0 walked west to (15,10) r7 - the x=16 wall is
# out of sight - turned back, reached (22,10) r24, then built the antilau sentinel r26). tools/minelist.py's first senja A
# tile is (22,10) (39 lost games, deadline r13, reach 7): list order (land.mines "order", v97) (22,10) -> (18,10) takes
# the builder round the east side first, 3 steps from (18,10)'s neighbour (19,10).
SJ_LAND_ONLY_A4 = (1000, ((18, 3), ((22, 10), (18, 10)), {"n": 0, "order": True}))
ARMS["S4"] = {"senja": {"land.mines": (1000, ((18, 3), ((22, 10), (18, 10)) + SJ_A, {"n": 0, "order": True}),
                                       ((18, 21), SJ_B, {"n": 3})),
                        "antilau.mode": SJ_MODE + (("land.mines", SJ_LAND_ONLY_A4),)}}
ARMS["X"] = dict(ARMS["S4"], **ARMS["A1"])
ARMS["S1A1"] = dict(ARMS["S1"], **ARMS["A1"])
# A1a / XS (the shipped arm): aland seat A only. X's seat-B half lost the tf69_aland_B puppet seed 1 that the base won
# (W r1000 4,400/3,180 -> L r1000 3,950/4,620) and flipped no seat-B puppet game to a win (p_X vs p_v75).
ARMS["A1a"] = {"aland": {"land.mines": (1000, ((3, 3), AL_A, {"n": 3, "from": 20})), "land.intercept": ICPT + ((3, 3),)}}
ARMS["XS"] = dict(ARMS["S4"], **ARMS["A1a"])
# gate_rcm: X lost aland A to CUTT 3/3 and the V75 mirror 3/3 (base W 3/3 and 2/3) -> split seat A into its two parts
ARMS["A2a"] = {"aland": {"land.intercept": ICPT + ((3, 3),)}}
ARMS["A3a"] = {"aland": {"land.mines": (1000, ((3, 3), AL_A, {"n": 3, "from": 20}))}}
# gate_split (aland A, seeds 1-2): A3a (the stand-tile mines) lost CUTT 2/2 and the mirror 2/2 where the base won 2/2 and
# 1/2; A2a (intercept only) had the base's results (CUTT W W, mirror W L). The stand tiles are not a fixed enemy path
# (tools/mineaudit.py: aland's pre-laid mines kill 2.6-5.2 % per mine) -> dropped. Shipped arm XS2 = S4 + A2a.
ARMS["XS2"] = dict(ARMS["S4"], **ARMS["A2a"])
# gate_rcm senja A: S4 (builder 0 off the opening) lost RUSHT 3/3 and CUTT 2/3 where the base won them all. S5 keeps the
# base's land builder (1) and only puts (22,10) -> (18,10) first in list order.
SJ_LAND_ONLY_A5 = (1000, ((18, 3), ((22, 10), (18, 10)), {"order": True}))
ARMS["S5"] = {"senja": {"land.mines": (1000, ((18, 3), ((22, 10), (18, 10)) + SJ_A, {"order": True}),
                                       ((18, 21), SJ_B, {"n": 3})),
                        "antilau.mode": SJ_MODE + (("land.mines", SJ_LAND_ONLY_A5),)}}
ARMS["XS3"] = dict(ARMS["S5"], **ARMS["A2a"])
# Y: tools/minelist.py lists (minelist_*.txt; only tiles whose deadline >= reach, ordered by deadline) on tjorn, dovre,
# lofoten, prepended in list order ("order") to each seat's existing list; a seat with none gets its own entry.
# gotland (5-7 lost games covered) and andoya B (new tiles cover 2-5 games; (14,5) / (13,4) already listed) left out.
TJ_B_OLD = ((14, 17), (12, 17), (21, 5), (21, 3), (21, 7), (20, 8), (19, 8), (21, 10), (21, 12), (19, 17))
LO_B_OLD = ((22, 19), (19, 22), (25, 19), (19, 25), (19, 20), (22, 17), (17, 22))
ARMS["Y"] = {
    "tjorn": {"land.mines": (500, ((3, 13), ((10, 16), (10, 17)), {"n": 1, "order": True, "first": True}),
                             ((17, 13), ((11, 17), (15, 2)) + TJ_B_OLD, {"n": 1, "order": True, "first": True}))},
    "dovre": {"land.mines": (1000, ((2, 2), ((17, 9),), {"n": 1, "from": 10}),
                             ((27, 27), ((24, 29), (17, 14), (13, 19)), {"n": 1, "from": 10, "order": True}))},
    "lofoten": {"land.mines": (600, ((1, 1), ((5, 13), (8, 5)), {"n": 2, "order": True}),
                               ((25, 25), ((21, 13),) + LO_B_OLD, {"n": 2, "order": True}))},
}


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
